"""The one scorer. Every metric for every system and rung comes from the logged components here.
No other script computes its own metric (tests/test_scorer.py checks that tables agree with this module)."""
import math
from pathlib import Path

import numpy as np

from common import ROOT, ari, read_jsonl, tokens


# ---------------- retrieval (binary gold): Hit@k = Recall@k as defined, NDCG@k with ideal DCG from all gold
def hit_at_k(ranked, gold, k):
    return float(bool(set(ranked[:k]) & set(gold)))


def ndcg_at_k(ranked, gold, k=5):
    gold = set(gold)
    dcg = sum(1.0 / math.log2(i + 2) for i, c in enumerate(ranked[:k]) if c in gold)
    ideal = sum(1.0 / math.log2(i + 2) for i in range(min(k, len(gold))))
    return dcg / ideal if ideal > 0 else 0.0


def off_strand_rate(ranked, chunk_strand, item_strand, k=5):
    top = ranked[:k]
    return float(np.mean([chunk_strand.get(c) != item_strand for c in top])) if top else 0.0


# ---------------- generation
def mcq_correct(row):
    return int(row.get("letter") is not None and row.get("letter") == row.get("answer_key"))


def copy_rate(answer, passages):
    """Share of answer tokens that appear in the cited passages (diagnostic for extractive copying)."""
    a = tokens(answer)
    if not a or not passages:
        return 0.0
    pool = set(t for p in passages for t in tokens(p))
    return sum(t in pool for t in a) / len(a)


def readability(answer):
    return ari(answer)


# ---------------- teacher ratings (rows from 07_rate_import.py)
def rated_ok(rec):
    return int(rec["rated_ok"])


# ---------------- device runs
def latency_summary(rows):
    lat = np.array([r["latency_s"] for r in rows if r.get("ok", True)])
    if len(lat) == 0:
        return {"median_s": float("nan"), "p95_s": float("nan"), "fail_rate": 1.0}
    return {"median_s": float(np.median(lat)), "p95_s": float(np.percentile(lat, 95)),
            "fail_rate": float(np.mean([not r.get("ok", True) for r in rows]))}


def energy_per_answer(rows):
    e = np.array([r["energy_j"] for r in rows if r.get("ok", True) and r.get("energy_j") is not None])
    return float(np.mean(e)) if len(e) else float("nan")


# ---------------- table-level scoring used by every report script
def retrieval_table(cfg, stream, split="test"):
    logs = ROOT / cfg["paths"]["logs"]
    items = {i["qid"]: i for i in read_jsonl(ROOT / cfg["paths"]["processed"] / f"stream{stream}_items.jsonl")}
    chunks = read_jsonl(ROOT / cfg["paths"]["processed"] / f"stream{stream}_chunks.jsonl")
    cstrand = {c["chunk_id"]: c.get("strand") for c in chunks}
    out = {}
    for path in sorted(Path(logs).glob(f"stream{stream}_retrieval_*.jsonl")):
        rows = [r for r in read_jsonl(path) if r["split"] == split and items[r["qid"]].get("gold_ids")]
        if not rows:
            continue
        mode = rows[0]["mode"]
        g = lambda r: items[r["qid"]]["gold_ids"]
        out[mode] = {"n": len(rows),
                     "R@1": float(np.mean([hit_at_k(r["ranked_ids"], g(r), 1) for r in rows])),
                     "R@5": float(np.mean([hit_at_k(r["ranked_ids"], g(r), 5) for r in rows])),
                     "R@10": float(np.mean([hit_at_k(r["ranked_ids"], g(r), 10) for r in rows])),
                     "NDCG@5": float(np.mean([ndcg_at_k(r["ranked_ids"], g(r), 5) for r in rows])),
                     "off_strand@5": float(np.mean([off_strand_rate(r["ranked_ids"], cstrand, items[r["qid"]].get("strand")) for r in rows]))}
    return out


def mcq_table(cfg, stream, split="test", qids=None):
    logs = ROOT / cfg["paths"]["logs"]
    out = {}
    for path in sorted(Path(logs).glob(f"stream{stream}_gen_*.jsonl")):
        rows = [r for r in read_jsonl(path) if r["split"] == split and r["type"] == "mcq" and (qids is None or r["qid"] in qids)]
        if rows:
            out[rows[0]["system"]] = {"n": len(rows), "accuracy": float(np.mean([mcq_correct(r) for r in rows])),
                                      "unparsed": float(np.mean([r.get("letter") is None for r in rows]))}
    return out
