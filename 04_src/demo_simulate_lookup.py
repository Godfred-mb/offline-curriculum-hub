"""DEMO ONLY. Simulates form 10 (timed notes lookup, rung L2) for 60 sampled test open items.
In the real study a teacher does this with a stopwatch and the offline notes. Never use this for real data.

Command:  python 04_src/demo_simulate_lookup.py
Output:   02_data/human/lookup.csv  (qid, teacher_id, seconds, answer)
"""
import csv

import numpy as np

from common import ROOT, done, is_demo, load_config, read_jsonl


def main():
    cfg = load_config()
    if not is_demo(cfg):
        raise SystemExit("Refused: this script invents data and runs in demo mode only.")
    rng = np.random.default_rng(cfg["seed"] + 1)
    items = [i for i in read_jsonl(ROOT / cfg["paths"]["processed"] / "streamB_items.jsonl") if i["split"] == "test" and i["type"] == "open"]
    pick = rng.choice(len(items), size=min(60, len(items)), replace=False)
    out = ROOT / cfg["paths"]["human"] / "lookup.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["qid", "teacher_id", "seconds", "answer"])
        for j in pick:
            it = items[j]
            ok = rng.random() < 0.55
            ans = it["reference_answer"] if ok else "I could not find this in the notes. It may be about another topic."
            w.writerow([it["qid"], f"R{1 + j % 4}", int(max(30, rng.normal(180, 60))), ans])
    done("synthetic lookup sheet written (60 items)", "python 04_src/06_make_rating_sheets.py")


if __name__ == "__main__":
    main()
