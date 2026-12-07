"""Import teacher rating sheets (form 07).

Rule 0 comes first: a rater without all five required consent boxes ticked is dropped with every rating, and a
partial set of consent columns stops the import. share6 is kept as a sharing flag and never drops anyone.
Then: attention items, unreadable values, duplicates. Then the primary outcome per output by rater majority
(correct == 2 and fit == 2 and not unsafe). A 1-1 split goes to a third rater if one exists, else it counts as not ok
and is flagged.

Command:  python 04_src/07_rate_import.py
Outputs:  05_experiments/logs/streamB_ratings.jsonl (one row per output), 06_results/tables/rater_screening.csv,
          02_data/human/ties.csv (outputs that need a third rater)
"""
import csv
import sys
from collections import defaultdict

from common import ROOT, done, load_config, raters_file, write_jsonl

CONSENT = ["consent1", "consent2", "consent3", "consent4", "consent5"]



def consenting_raters(rows):
    present = [c for c in CONSENT if c in rows[0]]
    if present and len(present) != len(CONSENT):
        sys.exit(f"Refused: partial consent columns {present}. All five (consent1..consent5) are required.")
    if not present:
        sys.exit("Refused: no consent columns in the rater registry.")
    keep, dropped = {}, []
    for r in rows:
        if all(str(r[c]).strip() in ("1", "yes", "Yes", "TRUE", "True") for c in CONSENT):
            keep[r["rater_id"]] = {"share6": str(r.get("share6", "0")).strip() in ("1", "yes", "Yes")}
        else:
            dropped.append(r["rater_id"])
    return keep, dropped


def yes(x):
    return str(x).strip().lower() in ("yes", "y", "1", "true")


def main():
    cfg = load_config()
    human = ROOT / cfg["paths"]["human"]
    registry = list(csv.DictReader(open(raters_file(cfg), encoding="utf-8")))
    keep, dropped = consenting_raters(registry)
    key = {r["item_code"]: r for r in csv.DictReader(open(human / "blind_key.csv", encoding="utf-8"))}
    ratings = list(csv.DictReader(open(human / "ratings.csv", encoding="utf-8")))
    screen = defaultdict(lambda: {"ratings": 0, "attention_fail": 0, "unreadable": 0, "duplicates": 0})
    seen, by_output = set(), defaultdict(list)
    for r in ratings:
        rid = r["rater_id"]
        if rid not in keep:
            continue
        s = screen[rid]
        if r["item_code"] == "ATTN_OK":
            s["attention_fail"] += int(str(r["correct_0_2"]) != "2")
            continue
        if r["item_code"] == "ATTN_BAD":
            s["attention_fail"] += int(str(r["correct_0_2"]) == "2")
            continue
        if (rid, r["item_code"]) in seen:
            s["duplicates"] += 1
            continue
        seen.add((rid, r["item_code"]))
        try:
            c, fi = int(r["correct_0_2"]), int(r["fit_0_2"])
            assert c in (0, 1, 2) and fi in (0, 1, 2)
        except (ValueError, AssertionError):
            s["unreadable"] += 1
            continue
        s["ratings"] += 1
        by_output[r["item_code"]].append({"rater": rid, "correct": c, "fit": fi, "unsafe": yes(r["unsafe_yes_no"]),
                                          "b1": yes(r["b1_claims_supported_yes_no"]), "b2": yes(r["b2_b9_level_and_scope_yes_no"]),
                                          "refusal_right": r.get("refusal_right_yes_no", "")})
    excluded = {rid for rid, s in screen.items() if s["attention_fail"] >= 2}
    rows = []
    for code, rs in by_output.items():
        rs = [x for x in rs if x["rater"] not in excluded]
        if not rs:
            continue
        oks = [int(x["correct"] == 2 and x["fit"] == 2 and not x["unsafe"]) for x in rs]
        tie = len(oks) >= 2 and sum(oks[:2]) == 1
        ok = oks[2] if (tie and len(oks) >= 3) else int(sum(oks[:2]) == 2 if len(oks) >= 2 else oks[0])
        k = key[code]
        rows.append({"qid": k["qid"], "system": k["system"], "item_code": code, "n_ratings": len(rs), "rated_ok": ok,
                     "tie_unresolved": bool(tie and len(oks) < 3), "unsafe_any": any(x["unsafe"] for x in rs),
                     "correct": [x["correct"] for x in rs], "fit": [x["fit"] for x in rs],
                     "b1": float(sum(x["b1"] for x in rs) / len(rs)), "b2": float(sum(x["b2"] for x in rs) / len(rs)),
                     "raters": [x["rater"] for x in rs]})
    write_jsonl(ROOT / cfg["paths"]["logs"] / "streamB_ratings.jsonl", rows)
    with open(human / "ties.csv", "w", newline="", encoding="utf-8") as f:     # for the third-rater round
        w = csv.writer(f)
        w.writerow(["item_code", "raters"])
        w.writerows([[r["item_code"], "|".join(r["raters"])] for r in rows if r["tie_unresolved"]])
    out = ROOT / cfg["paths"]["tables"] / "rater_screening.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rater_id", "ratings_kept", "attention_fail", "unreadable", "duplicates", "excluded", "share6"])
        for rid in sorted(keep):
            s = screen[rid]
            w.writerow([rid, s["ratings"], s["attention_fail"], s["unreadable"], s["duplicates"], rid in excluded, keep[rid]["share6"]])
    print(f"  consent rule: kept {len(keep)} raters, dropped {len(dropped)} {dropped} with all their ratings.")
    n_ties = sum(r["tie_unresolved"] for r in rows)
    print(f"  {len(rows)} rated outputs, {n_ties} unresolved 1-1 ties (counted as not ok until a third rating arrives).")
    if n_ties:
        print("  Third-rater round: python 04_src/06_make_rating_sheets.py --tiebreak, collect, then run this import again.")
    done("ratings imported to 05_experiments/logs/streamB_ratings.jsonl", "python 04_src/08_device_bench.py")


if __name__ == "__main__":
    main()
