"""Integrity report on human data (rule 32): makes fabrication and careless rating visible to the supervisor.

Checks per rater: submissions by day and hour, time per item, exact duplicate rows, straight-lining (one value
on nearly every item), attention items, and correlations between correct and fit that look too clean.

Command:  python 04_src/13_integrity_report.py
Output:   06_results/tables/integrity_report.csv
"""
import csv
from collections import Counter, defaultdict

import numpy as np

from common import ROOT, done, load_config


def main():
    cfg = load_config()
    rows = list(csv.DictReader(open(ROOT / cfg["paths"]["human"] / "ratings.csv", encoding="utf-8")))
    by = defaultdict(list)
    for r in rows:
        by[r["rater_id"]].append(r)
    out = []
    for rid, rs in sorted(by.items()):
        days = Counter(r["submitted_at"][:10] for r in rs)
        hours = Counter(r["submitted_at"][11:13] for r in rs)
        secs = np.array([float(r["seconds_on_item"] or 0) for r in rs])
        sig = Counter(tuple(r[k] for k in r if k not in ("submitted_at", "seconds_on_item")) for r in rs)
        dup = sum(v - 1 for v in sig.values() if v > 1)
        pairs = Counter((r["correct_0_2"], r["fit_0_2"]) for r in rs)
        straight = max(pairs.values()) / len(rs)
        c = np.array([float(r["correct_0_2"]) for r in rs])
        f_ = np.array([float(r["fit_0_2"]) for r in rs])
        corr = float(np.corrcoef(c, f_)[0, 1]) if c.std() > 0 and f_.std() > 0 else float("nan")
        attn = sum((r["item_code"] == "ATTN_OK" and r["correct_0_2"] != "2") or (r["item_code"] == "ATTN_BAD" and r["correct_0_2"] == "2") for r in rs)
        flags = []
        if np.median(secs) < 10:
            flags.append("very fast")
        if dup:
            flags.append("duplicate rows")
        if straight > 0.9:
            flags.append("straight-lining")
        if attn:
            flags.append("attention failed")
        if corr > 0.98:
            flags.append("too-clean correlation")
        out.append([rid, len(rs), dict(days), dict(hours), round(float(np.median(secs)), 1), dup, round(straight, 3), round(corr, 3), attn, "; ".join(flags) or "none"])
    with open(ROOT / cfg["paths"]["tables"] / "integrity_report.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rater_id", "rows", "by_day", "by_hour", "median_seconds", "duplicate_rows", "max_pair_share", "corr_correct_fit", "attention_failed", "flags"])
        w.writerows(out)
    print(f"  {len(out)} raters checked. Flags: {[o[-1] for o in out]}")
    done("integrity report written for the supervisor", "python 04_src/14_tables_from_logs.py")


if __name__ == "__main__":
    main()
