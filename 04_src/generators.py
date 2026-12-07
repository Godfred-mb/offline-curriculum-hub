"""One client for every language model. Backends:
  mock               offline, free, answers from the demo's hidden truth with noise (demo only)
  openai_compatible  llama-server on the Pi (http://<hub>:8080/v1) or any OpenAI-style endpoint; key from an env variable
  transformers       Hugging Face model on a Colab GPU (requirements-extra.txt)
Every reply is cached on (model, temperature, messages, run), so stopped runs resume and repeats cost nothing."""
import json
import os
import re
import time
import urllib.request
from pathlib import Path

import numpy as np

from common import stable_hash


class Cache:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.store = {}
        if self.path.exists():
            for line in open(self.path, encoding="utf-8"):
                if line.strip():
                    r = json.loads(line)
                    self.store[r["key"]] = r
        self.hits = 0

    def get(self, key):
        r = self.store.get(key)
        if r:
            self.hits += 1
        return r

    def put(self, key, record):
        record = {"key": key, **record}
        self.store[key] = record
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


class Generator:
    def __init__(self, spec, server, cache, truth=None):
        self.spec, self.server, self.cache = spec, server, cache
        self.backend, self.name = spec["backend"], spec["name"]
        self.truth = truth or {}
        self._hf = None

    def chat(self, messages, item=None, context_ids=None, run=0, temperature=None):
        temperature = self.server["temperature"] if temperature is None else temperature
        key = stable_hash(self.name, temperature, json.dumps(messages, sort_keys=True), run)
        if self.backend == "mock" and item is not None:   # demo items can share wording; keep the mock per item
            key = stable_hash(key, item["qid"])
        hit = self.cache.get(key)
        if hit:
            return hit["text"], hit["tokens_in"], hit["tokens_out"], 0.0, True
        t0 = time.perf_counter()
        if self.backend == "mock":
            text = self._mock(item, context_ids or [], run)
        elif self.backend == "openai_compatible":
            text = self._http(messages, temperature)
        elif self.backend == "transformers":
            text = self._hf_generate(messages)
        else:
            raise ValueError(f"Unknown backend {self.backend}. Use mock, openai_compatible or transformers.")
        secs = time.perf_counter() - t0
        tin = sum(len(m["content"].split()) for m in messages)
        tout = len(text.split())
        self.cache.put(key, {"model": self.name, "text": text, "tokens_in": tin, "tokens_out": tout, "seconds": secs})
        return text, tin, tout, secs, False

    # ---------- backends
    def _http(self, messages, temperature):
        key = os.environ.get(self.server.get("api_key_env", ""), "none")
        body = json.dumps({"model": self.name, "messages": messages, "temperature": temperature,
                           "max_tokens": self.server["max_tokens"]}).encode()
        req = urllib.request.Request(self.server["base_url"].rstrip("/") + "/chat/completions", data=body,
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    return json.loads(r.read())["choices"][0]["message"]["content"].strip()
            except Exception as e:  # server busy or unreachable
                if attempt == 2:
                    raise SystemExit(f"Model server at {self.server['base_url']} failed: {e}. Is llama-server running? See Appendix A, A9.")
                time.sleep(2 * (attempt + 1))

    def _hf_generate(self, messages):
        if self._hf is None:
            from transformers import pipeline  # requirements-extra.txt
            self._hf = pipeline("text-generation", model=self.name, device_map="auto")
        out = self._hf(messages, max_new_tokens=self.server["max_tokens"], do_sample=False)
        return out[0]["generated_text"][-1]["content"].strip()

    def _mock(self, item, context_ids, run):
        """Answers from the hidden truth: better when a gold passage is in context, worse on hard items."""
        seed = int(stable_hash(self.name, item["qid"], run)[:8], 16)
        rng = np.random.default_rng(seed)
        gold_in = bool(set(item.get("gold_ids", [])) & set(context_ids))
        diff = self.truth.get(item["qid"], {}).get("difficulty", 0.5)
        q = self.spec.get("demo_quality", 0.5)
        if item.get("source", "").startswith("arc"):
            gold_in = bool(context_ids) and rng.random() < 0.6
        p_ok = float(np.clip(q + (0.22 if gold_in else -0.22) - 0.25 * (diff - 0.5), 0.03, 0.97))
        ok = rng.random() < p_ok
        if item["type"] == "mcq":
            letters = item.get("labels") or list("ABCD")[: len(item["options"])]
            wrong = [x for x in letters if x != item["answer_key"]]
            return f"Answer: {item['answer_key'] if ok else rng.choice(wrong)}"
        cite = f" [passage {context_ids[0]}]" if context_ids else ""
        if ok:
            return item.get("reference_answer", "Correct answer.") + cite
        return "This topic is about something else entirely, and the learner should memorise the definition." + cite


LETTER = re.compile(r"\b(?:answer\s*[:\-]?\s*)?\(?([A-E])\)?\b", re.I)


def parse_letter(text, labels):
    m = re.search(r"answer\s*[:\-]?\s*\(?([A-E1-5])\)?", text, re.I) or LETTER.search(text)
    if not m:
        return None
    x = m.group(1).upper()
    return x if x in labels else None
