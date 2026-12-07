"""Run every retriever once, before any generation, and log the ranked passages per item (fixes the baseline's
generator-dependent retrieval scores). The scorer reads these logs.

Command:  python 04_src/04_retrieve.py [--stream A|B|both]
Output:   05_experiments/logs/stream{A,B}_retrieval_{mode}.jsonl  (qid, split, mode, ranked_ids, scores, best_sem, ms)
"""
import argparse
import time

from common import ROOT, done, load_config, read_jsonl, seed_all, write_jsonl
from retrieval import Retriever

MODES = ["bm25_top1", "strand_rule", "dense", "hybrid", "hybrid_ce", "full"]


def run_stream(cfg, stream):
    proc = ROOT / cfg["paths"]["processed"]
    chunks = read_jsonl(proc / f"stream{stream}_chunks.jsonl")
    items = read_jsonl(proc / f"stream{stream}_items.jsonl")
    if not chunks:
        print(f"  Stream {stream}: no passages, retrieval skipped (generation runs without context).")
        return
    ret = Retriever(chunks, cfg)
    modes = MODES if stream == "B" else ["bm25_top1", "dense", "hybrid", "hybrid_ce", "full"]
    for mode in modes:
        rows = []
        for it in items:
            t0 = time.perf_counter()
            order, scores, best = ret.retrieve(it["question"], it.get("strand"), it.get("grade"), mode=mode)
            rows.append({"qid": it["qid"], "split": it["split"], "mode": mode,
                         "ranked_ids": [chunks[i]["chunk_id"] for i in order], "scores": [round(float(s), 6) for s in scores],
                         "best_sem": None if best is None else round(float(best), 6), "ms": round((time.perf_counter() - t0) * 1000, 2)})
        write_jsonl(ROOT / cfg["paths"]["logs"] / f"stream{stream}_retrieval_{mode}.jsonl", rows)
        print(f"  Stream {stream}: logged {mode} for {len(rows)} items")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stream", default="both", choices=["A", "B", "both"])
    a = ap.parse_args()
    cfg = load_config()
    seed_all(cfg["seed"])
    for s in (["A", "B"] if a.stream == "both" else [a.stream]):
        run_stream(cfg, s)
    done("retrieval logs written to 05_experiments/logs", "python 04_src/05_generate.py --dry-run   (then without --dry-run)")


if __name__ == "__main__":
    main()
