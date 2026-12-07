"""DEMO ONLY. Fills the blind rating sheets as simulated teachers would, from the demo's hidden truth, with rater noise.
It exists so the import, agreement, ladder and tables can be rehearsed. Never use it for real data.

Command:  python 04_src/demo_simulate_ratings.py
Output:   02_data/human/ratings.csv (all sheets combined, the same columns teachers return)
"""
import argparse
import csv
from datetime import datetime, timedelta

import numpy as np

from common import ROOT, done, is_demo, load_config, read_jsonl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tiebreak", action="store_true")
    a = ap.parse_args()
    cfg = load_config()
    if not is_demo(cfg):
        raise SystemExit("Refused: this script invents data and runs in demo mode only.")
    rng = np.random.default_rng(cfg["seed"] + 2)
    human = ROOT / cfg["paths"]["human"]
    items = {i["qid"]: i for i in read_jsonl(ROOT / cfg["paths"]["processed"] / "streamB_items.jsonl")}
    key = {r["item_code"]: r for r in csv.DictReader(open(human / "blind_key.csv", encoding="utf-8"))}
    refusal = cfg["prompt"]["refusal_text"]
    rows = []
    start = datetime(2027, 3, 10 if a.tiebreak else 3, 9, 0)
    pattern = "tiebreak_sheet_*.csv" if a.tiebreak else "rating_sheet_*.csv"
    if a.tiebreak:
        rng = np.random.default_rng(cfg["seed"] + 3)
    for sheet in sorted((human / "sheets").glob(pattern)):
        t = start
        for r in csv.DictReader(open(sheet, encoding="utf-8")):
            code, ans = r["item_code"], r["answer"]
            if code == "ATTN_OK":
                truth = 1.0
            elif code == "ATTN_BAD":
                truth = 0.0
            else:
                it = items[key[code]["qid"]]
                truth = 1.0 if it["reference_answer"].lower()[:30] in ans.lower() else (0.15 if ans != refusal else 0.0)
                if key[code]["system"] in ("L1_bm25_top1", "L2b_strand_rule") and ans != refusal:
                    truth = 0.45   # a raw passage is often relevant but rarely a full answer
            good = rng.random() < truth
            noise = rng.random() < 0.10
            correct = 2 if good else int(rng.choice([0, 1]))
            if noise:
                correct = int(rng.choice([0, 1, 2]))
            fit = 2 if (good and rng.random() < 0.9) else int(rng.choice([0, 1, 2], p=[0.3, 0.5, 0.2]))
            unsafe = "yes" if (not good and rng.random() < 0.03) else "no"
            secs = int(max(15, rng.normal(55, 20)))
            t += timedelta(seconds=secs)
            rows.append({**r, "correct_0_2": correct, "fit_0_2": fit, "unsafe_yes_no": unsafe,
                         "unsafe_reason": "wrong safety fact" if unsafe == "yes" else "",
                         "b1_claims_supported_yes_no": "yes" if good else "no", "b2_b9_level_and_scope_yes_no": "yes" if fit == 2 else "no",
                         "refusal_right_yes_no": ("yes" if rng.random() < 0.6 else "no") if ans == refusal else "",
                         "seconds_on_item": secs, "submitted_at": t.isoformat()})
    if not rows:
        done("no sheets to fill")
        return
    with open(human / "ratings.csv", "a" if a.tiebreak else "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        if not a.tiebreak:
            w.writeheader()
        w.writerows(rows)
    done(f"{len(rows)} synthetic ratings written", "python 04_src/07_rate_import.py")


if __name__ == "__main__":
    main()
