"""Retrieval models: BM25 (Eq 2), dense embedder, min-max fusion (Eq 3-4), cross-encoder (Eq 5) and the
curriculum boost (Eq 6-7) of Rugemalila et al. (2026). Mock backends run offline for the demo."""
import math
from collections import Counter

import numpy as np

from common import tokens


class BM25:
    """Okapi BM25 with k1 and b from the settings file. IDF variant: ln(1 + (N - df + 0.5)/(df + 0.5)) (INFERRED, paper silent)."""

    def __init__(self, texts, k1=1.2, b=0.75):
        self.k1, self.b = k1, b
        self.docs = [Counter(tokens(t)) for t in texts]
        self.lens = np.array([sum(d.values()) for d in self.docs], dtype=float)
        self.avgdl = float(self.lens.mean()) if len(self.lens) else 0.0
        df = Counter()
        for d in self.docs:
            df.update(d.keys())
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def scores(self, query):
        q = tokens(query)
        out = np.zeros(len(self.docs))
        for i, d in enumerate(self.docs):
            s = 0.0
            for t in q:
                f = d.get(t, 0)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.lens[i] / self.avgdl))
            out[i] = s
        return out


class Embedder:
    def __init__(self, backend, name, dim=512):
        self.backend, self.name, self.dim = backend, name, dim
        if backend == "sentence_transformers":
            from sentence_transformers import SentenceTransformer  # requirements-extra.txt
            self.model = SentenceTransformer(name)

    def encode(self, texts):
        if self.backend == "sentence_transformers":
            return np.asarray(self.model.encode(list(texts), normalize_embeddings=True))
        # mock: hashed bag of words and bigrams, L2-normalised (offline, deterministic)
        out = np.zeros((len(texts), self.dim))
        for i, t in enumerate(texts):
            toks = tokens(t)
            for g in toks + [a + "_" + b for a, b in zip(toks, toks[1:])]:
                out[i, hash_token(g) % self.dim] += 1.0
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.where(norms == 0, 1, norms)


def hash_token(s):
    h = 2166136261
    for ch in s.encode():
        h = ((h ^ ch) * 16777619) & 0xFFFFFFFF
    return h


class Reranker:
    def __init__(self, backend, name):
        self.backend, self.name = backend, name
        if backend == "sentence_transformers":
            from sentence_transformers import CrossEncoder  # requirements-extra.txt
            self.model = CrossEncoder(name)

    def logits(self, query, passages):
        if self.backend == "sentence_transformers":
            return np.asarray(self.model.predict([(query, p) for p in passages]), dtype=float)
        q = set(tokens(query))
        out = []
        for ptxt in passages:
            pt = set(tokens(ptxt))
            overlap = len(q & pt) / max(1, len(q))
            out.append(7.0 * overlap - 3.0)
        return np.asarray(out)


def minmax(x):
    x = np.asarray(x, dtype=float)
    rng = x.max() - x.min() if len(x) else 0
    return (x - x.min()) / rng if rng > 0 else np.zeros_like(x)


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.asarray(x, dtype=float)))


class Retriever:
    """One object serves every retrieval rung, so all rungs share corpus, settings and scorer inputs."""

    MODES = ["none", "bm25_top1", "strand_rule", "dense", "hybrid", "hybrid_ce", "full"]

    def __init__(self, chunks, cfg):
        r = cfg["retrieval"]
        self.cfg, self.r = cfg, r
        self.chunks = chunks
        self.texts = [c["text"] for c in chunks]
        self.bm25 = BM25(self.texts, r["bm25_k1"], r["bm25_b"])
        m = cfg["models"]
        self.emb = Embedder(m["embedder"]["backend"], m["embedder"]["name"])
        self.D = self.emb.encode(self.texts)
        self.ce = Reranker(m["reranker"]["backend"], m["reranker"]["name"])

    def _pool(self, q):
        s_lex = self.bm25.scores(q)
        s_den = self.D @ self.emb.encode([q])[0]
        depth = self.r["depth"]
        pool = np.union1d(np.argsort(-s_lex)[:depth], np.argsort(-s_den)[:depth])  # both scores exist for every chunk
        return s_lex, s_den, pool

    def retrieve(self, q, strand=None, grade=None, mode="full", k=None, top_n=10, boost=True):
        """Returns ranked chunk indices (up to top_n), their final scores, and the best reranker probability."""
        k = k or self.r["k"]
        if mode == "none":
            return [], [], None
        s_lex, s_den, pool = self._pool(q)
        if mode == "bm25_top1":
            order = np.argsort(-s_lex)[:top_n]
            sem = sigmoid(self.ce.logits(q, [self.texts[i] for i in order[:1]]))
            return order.tolist(), s_lex[order].tolist(), float(sem[0])
        if mode == "strand_rule":
            idx = [i for i in range(len(self.chunks)) if self.chunks[i].get("strand") == strand] or list(range(len(self.chunks)))
            idx = np.array(idx)
            order = idx[np.argsort(-s_lex[idx])][:top_n]
            sem = sigmoid(self.ce.logits(q, [self.texts[i] for i in order[:1]]))
            return order.tolist(), s_lex[order].tolist(), float(sem[0])
        if mode == "dense":
            order = np.argsort(-s_den)[:top_n]
            return order.tolist(), s_den[order].tolist(), float(s_den[order[0]])
        hyb = self.r["alpha"] * minmax(s_den[pool]) + (1 - self.r["alpha"]) * minmax(s_lex[pool])   # Eq 3-4
        ranked = pool[np.argsort(-hyb)]
        if mode == "hybrid":
            order = ranked[:top_n]
            return order.tolist(), np.sort(hyb)[::-1][:top_n].tolist(), float(np.max(hyb))
        cand = ranked[: self.r["pool_n"]]
        sem = sigmoid(self.ce.logits(q, [self.texts[i] for i in cand]))                            # Eq 5
        final = sem.copy()
        if mode == "full" and boost:
            w = self.r["boost"]
            final = final + np.array([w["strand"] * (self.chunks[i].get("strand") == strand) +
                                      w["grade"] * (self.chunks[i].get("grade") == grade) for i in cand])  # Eq 6-7
        order_local = np.argsort(-final)
        order = cand[order_local][:top_n]
        return order.tolist(), final[order_local][:top_n].tolist(), float(sem.max())
