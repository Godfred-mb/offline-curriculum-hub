"""Make blind rating sheets (form 07) for the teacher panel.

Each output of every rated system on the Stream B test open items gets a blind code and two raters. Order is
randomised per rater. Two attention items (one known-correct, one known-wrong) are seeded in every sheet.
The key that links codes to systems stays private in 02_data/human/ (never shown to raters, never pushed).

Command:  python 04_src/06_make_rating_sheets.py [--raters R1 R2 R3 R4 R5]
Outputs:  02_data/human/sheets/rating_sheet_<rater>.csv, 02_data/human/blind_key.csv
"""
import argparse
import csv

import numpy as np

from common import ROOT, done, load_config, raters_file, read_jsonl

COLS = ["rater_id", "item_code", "question", "answer", "passages_shown_after_step1",
        "correct_0_2", "fit_0_2", "unsafe_yes_no", "unsafe_reason", "b1_claims_supported_yes_no",
        "b2_b9_level_and_scope_yes_no", "refusal_right_yes_no", "comment", "seconds_on_item", "submitted_at"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raters", nargs="*")
    ap.add_argument("--tiebreak", action="store_true", help="sheets for a third rater on 1-1 ties (after 07_rate_import.py)")
    a = ap.parse_args()
    cfg = load_config()
    rng = np.random.default_rng(cfg["seed"])
    human = ROOT / cfg["paths"]["human"]
    registry = list(csv.DictReader(open(raters_file(cfg), encoding="utf-8")))
    consenting = [r["rater_id"] for r in registry if all(str(r.get(f"consent{i}", "0")).strip() in ("1", "yes", "Yes") for i in range(1, 6))]
    raters = a.raters or consenting   # sheets go only to teachers who ticked all five required boxes
    if a.tiebreak:
        return tiebreak(human, raters, rng)
    proc = ROOT / cfg["paths"]["processed"]
    items = {i["qid"]: i for i in read_jsonl(proc / "streamB_items.jsonl")}
    chunks = {c["chunk_id"]: c for c in read_jsonl(proc / "streamB_chunks.jsonl")}
    outputs = []
    for s in cfg["rated_systems"]:
        for r in read_jsonl(ROOT / cfg["paths"]["logs"] / f"streamB_gen_{s}.jsonl"):
            if r["split"] == "test" and r["type"] == "open":
                outputs.append((s, r))
    lookup = human / "lookup.csv"
    if lookup.exists():
        for row in csv.DictReader(open(lookup, encoding="utf-8")):
            outputs.append(("L2_notes_lookup", {"qid": row["qid"], "answer": row["answer"], "cited_ids": [], "refused": False}))
    codes = rng.permutation(len(outputs))
    key_rows, assign = [], {r: [] for r in raters}
    core = [r for r in raters]
    for n, (s, out) in enumerate(outputs):
        code = f"X{codes[n]:05d}"
        key_rows.append({"item_code": code, "system": s, "qid": out["qid"]})
        pair = rng.choice(core, size=2, replace=False)
        passages = " || ".join(chunks[c]["text"][:300] for c in out.get("cited_ids", []) if c in chunks)
        for r in pair:
            assign[r].append({"item_code": code, "question": items[out["qid"]]["question"], "answer": out["answer"],
                              "passages_shown_after_step1": passages})
    sheets = human / "sheets"
    sheets.mkdir(parents=True, exist_ok=True)
    for r, rows in assign.items():
        rows.append({"item_code": "ATTN_OK", "question": "What do plants need for photosynthesis?",
                     "answer": "Plants need light, water and carbon dioxide to make food.", "passages_shown_after_step1": ""})
        rows.append({"item_code": "ATTN_BAD", "question": "What do plants need for photosynthesis?",
                     "answer": "Plants make food from the sound of thunder.", "passages_shown_after_step1": ""})
        order = rng.permutation(len(rows))
        with open(sheets / f"rating_sheet_{r}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            w.writeheader()
            for j in order:
                w.writerow({"rater_id": r, **rows[j]})
    with open(human / "blind_key.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["item_code", "system", "qid"])
        w.writeheader()
        w.writerows(key_rows)
    print(f"  {len(outputs)} outputs, {len(raters)} raters, about {2 * len(outputs) // max(1, len(raters))} ratings each.")
    done("blind sheets in 02_data/human/sheets (give each teacher only their own sheet)",
         "demo: python 04_src/demo_simulate_ratings.py | real: collect sheets, then python 04_src/07_rate_import.py")


def tiebreak(human, raters, rng):
    ties = list(csv.DictReader(open(human / "ties.csv", encoding="utf-8")))
    first = {}
    for sheet in (human / "sheets").glob("rating_sheet_*.csv"):
        for r in csv.DictReader(open(sheet, encoding="utf-8")):
            first.setdefault(r["item_code"], r)
    assign = {r: [] for r in raters}
    for t in ties:
        free = [r for r in raters if r not in t["raters"].split("|")]
        if free:
            src = first[t["item_code"]]
            assign[rng.choice(free)].append({k: src[k] for k in ("item_code", "question", "answer", "passages_shown_after_step1")})
    for r, rows in assign.items():
        if rows:
            with open(human / "sheets" / f"tiebreak_sheet_{r}.csv", "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=COLS)
                w.writeheader()
                for j in rng.permutation(len(rows)):
                    w.writerow({"rater_id": r, **rows[j]})
    done(f"third-rater sheets for {len(ties)} tied outputs",
         "demo: python 04_src/demo_simulate_ratings.py --tiebreak | real: collect, then python 04_src/07_rate_import.py")


if __name__ == "__main__":
    main()
