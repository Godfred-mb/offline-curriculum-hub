"""Supporting objective (RQ2): ARC to NaCCA transfer gap and recovery with local development data.

Settings are re-selected, never trained: retriever mode in {hybrid_ce, full} and k in {1, 3, 5}.
  A: choose on ARC dev, evaluate on NaCCA test MCQ.   B10: choose on 10% NaCCA dev.   B25: choose on all NaCCA dev.

Command:  python 04_src/11_transfer.py
Output:   06_results/tables/transfer.csv
"""
import csv
import itertools

import numpy as np

import scorer
from common import ROOT, done, is_demo, load_config, read_jsonl
from generators import Cache, Generator, parse_letter

GRID = list(itertools.product(["hybrid_ce", "full"], [1, 3, 5]))


def accuracy(cfg, stream, items, mode, k, gen):
    logs = ROOT / cfg["paths"]["logs"]
    path = logs / f"stream{stream}_retrieval_{mode}.jsonl"
    if not path.exists():
        return float("nan")
    rlog = {r["qid"]: r for r in read_jsonl(path)}
    chunks = {c["chunk_id"]: c for c in read_jsonl(ROOT / cfg["paths"]["processed"] / f"stream{stream}_chunks.jsonl")}
    rows = []
    for it in items:
        ids = rlog[it["qid"]]["ranked_ids"][:k]
        labels = it.get("labels") or list("ABCD")[: len(it["options"])]
        q = it["question"] + "\nOptions: " + "  ".join(f"{l}. {o}" for l, o in zip(labels, it["options"])) + "\nReply with: Answer: <letter>"
        msgs = [{"role": "system", "content": cfg["prompt"]["variants"][cfg["prompt"]["variant"]]},
                {"role": "user", "content": "Study materials:\n" + "\n".join(chunks[c]["text"] for c in ids) + "\n\nQuestion: " + q}]
        text, *_ = gen.chat(msgs, it, ids)
        rows.append({"letter": parse_letter(text, labels), "answer_key": it["answer_key"]})
    return float(np.mean([scorer.mcq_correct(r) for r in rows])) if rows else float("nan")


def best(cfg, stream, items, gen):
    scores = {(m, k): accuracy(cfg, stream, items, m, k, gen) for m, k in GRID}
    return max(scores, key=lambda x: (np.nan_to_num(scores[x], nan=-1), -x[1]))


def main():
    cfg = load_config()
    proc = ROOT / cfg["paths"]["processed"]
    truth = {r["qid"]: r for r in read_jsonl(ROOT / cfg["paths"]["synthetic"] / "hidden_truth.jsonl")} if is_demo(cfg) else {}
    gen = Generator(cfg["models"]["generators"]["main"], cfg["models"]["server"], Cache(ROOT / cfg["paths"]["cache"] / "replies.jsonl"), truth)
    a_dev = [i for i in read_jsonl(proc / "streamA_items.jsonl") if i["split"] == "dev"]
    b = [i for i in read_jsonl(proc / "streamB_items.jsonl") if i["type"] == "mcq"]
    b_test = [i for i in b if i["split"] == "test"]
    sets = {"A (ARC dev)": ("A", a_dev), "B10 (10% NaCCA dev)": ("B", [i for i in b if i.get("adapt10")]),
            "B25 (25% NaCCA dev)": ("B", [i for i in b if i["split"] == "dev"])}
    rows = []
    for name, (stream, dev) in sets.items():
        if not dev:
            rows.append([name, 0, "", "", ""])
            continue
        mode, k = best(cfg, stream, dev, gen)
        acc = accuracy(cfg, "B", b_test, mode, k, gen)
        rows.append([name, len(dev), mode, k, round(acc, 4)])
        print(f"  settings chosen on {name}: {mode}, k={k} -> NaCCA test MCQ accuracy {acc:.3f}")
    with open(ROOT / cfg["paths"]["tables"] / "transfer.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["selection_set", "n_dev_items", "retriever", "k", "nacca_test_mcq_accuracy"])
        w.writerows(rows)
    done("transfer table written", "python 04_src/12_cost.py")


if __name__ == "__main__":
    main()
