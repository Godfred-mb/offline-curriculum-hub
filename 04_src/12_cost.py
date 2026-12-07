"""Cost per answer from the device logs: latency (median, p95), joules per answer, battery hours, cedis per 1,000 answers.

Command:  python 04_src/12_cost.py
Output:   06_results/tables/cost.csv
"""
import csv
import glob
import math

import numpy as np

import scorer
from common import ROOT, done, load_config, read_jsonl


def main():
    cfg = load_config()
    c, budget = cfg["cost"], cfg["device"]["budget_p95_s"]
    usable_wh = c["battery_wh_nominal"] * c["battery_usable_share"]
    amort = c["hub_cost_ghs"] / (c["life_years"] * c["school_days_per_year"] * c["answers_per_day"]) * 1000
    rows = []
    for path in sorted(glob.glob(str(ROOT / cfg["paths"]["logs"] / "device_*_p*.jsonl"))):
        logs = read_jsonl(path)
        system = path.split("device_")[1].rsplit("_p", 1)[0]
        phones = logs[0]["phones"]
        lat = scorer.latency_summary(logs)
        j = scorer.energy_per_answer(logs)
        ok = [r for r in logs if r["ok"]]
        mean_power = (sum(r["energy_j"] for r in ok if r["energy_j"]) / sum(r["latency_s"] for r in ok) * phones) if ok and not math.isnan(j) else float("nan")
        hours = usable_wh / mean_power if mean_power and not math.isnan(mean_power) else float("nan")
        energy_ghs = (j / 3.6e6 * 1000 * c["tariff_ghs_per_kwh"]) if c["tariff_ghs_per_kwh"] else None
        rows.append([system, phones, len(logs), round(lat["median_s"], 2), round(lat["p95_s"], 2), lat["p95_s"] <= budget,
                     round(lat["fail_rate"], 4), round(j, 1), round(j * 1000 / 3600, 2), round(hours, 1),
                     round(amort, 2), "CHECK tariff" if energy_ghs is None else round(energy_ghs, 4)])
    with open(ROOT / cfg["paths"]["tables"] / "cost.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["system", "phones", "n_runs", "median_s", "p95_s", "within_budget", "fail_rate", "joules_per_answer",
                    "wh_per_1000_answers", "battery_hours", "ghs_per_1000_answers_hardware", "ghs_per_1000_answers_energy"])
        w.writerows(rows)
    print(f"  {len(rows)} system x phone settings. Hardware share: GHS {amort:.2f} per 1,000 answers (ASSUMPTION inputs in config).")
    done("cost table written", "python 04_src/13_integrity_report.py")


if __name__ == "__main__":
    main()
