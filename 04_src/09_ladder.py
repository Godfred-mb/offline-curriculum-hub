"""Benchmark ladder on the primary metric: the main system against every rung on identical items, with exact
McNemar, Holm over the pre-declared family, strand-stratified bootstrap intervals and equivalence tests.
The main system is never re-tuned after this step.

Command:  python 04_src/09_ladder.py
Outputs:  06_results/tables/ladder_primary.csv, rated_share.csv, agreement.csv, retrieval_streamB.csv,
          mcq_streamA.csv, mcq_streamB.csv
"""
import csv
from collections import defaultdict

import numpy as np

import scorer
import stats
from common import ROOT, done, load_config, read_jsonl


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main():
    cfg = load_config()
    st, tables = cfg["statistics"], ROOT / cfg["paths"]["tables"]
    items = {i["qid"]: i for i in read_jsonl(ROOT / cfg["paths"]["processed"] / "streamB_items.jsonl")}
    rated = read_jsonl(ROOT / cfg["paths"]["logs"] / "streamB_ratings.jsonl")
    out = defaultdict(dict)
    for r in rated:
        out[r["system"]][r["qid"]] = scorer.rated_ok(r)

    # rated share per system (with interval over items)
    share_rows = []
    for s, d in sorted(out.items()):
        v = np.array(list(d.values()))
        strata = [items[q]["strand"] for q in d]
        m, lo, hi = stats.paired_bootstrap(v, np.zeros_like(v), strata, st["n_boot"], cfg["seed"])
        share_rows.append([s, len(v), round(m, 4), round(lo, 4), round(hi, 4)])
    write_csv(tables / "rated_share.csv", ["system", "n", "share", "lo95", "hi95"], share_rows)

    # ladder: main vs each family rung on the items both have
    main = out["MAIN"]
    rows, pvals = [], []
    for rung in st["family"]:
        common = sorted(set(main) & set(out.get(rung, {})))
        if not common:
            rows.append([rung, 0] + [""] * 9)
            pvals.append(1.0)
            continue
        a = np.array([main[q] for q in common])
        b = np.array([out[rung][q] for q in common])
        strata = [items[q]["strand"] for q in common]
        n01, n10, p = stats.mcnemar_exact(a, b)
        d, lo, hi = stats.paired_bootstrap(a, b, strata, st["n_boot"], cfg["seed"])
        eq = stats.tost(a, b, strata, st["margin"], st["n_boot"], cfg["seed"]) if rung in st["equivalence"] else None
        rows.append([rung, len(common), round(a.mean(), 4), round(b.mean(), 4), round(d, 4), round(lo, 4), round(hi, 4),
                     n10, n01, float(f"{p:.3g}"), ("yes" if eq["equivalent"] else "no") if eq else "not planned"])
        pvals.append(p)
    adj = stats.holm(pvals)
    rows = [r[:10] + [float(f"{adj[i]:.3g}")] + r[10:] for i, r in enumerate(rows)]
    write_csv(tables / "ladder_primary.csv",
              ["rung", "n_items", "main_share", "rung_share", "diff", "lo95", "hi95", "main_only_ok", "rung_only_ok", "p_mcnemar", "p_holm", "equivalent_tost90"],
              rows)

    # agreement (human-human ceiling for any automatic judge)
    units_c = [r["correct"] for r in rated if len(r["correct"]) >= 2]
    units_f = [r["fit"] for r in rated if len(r["fit"]) >= 2]
    write_csv(tables / "agreement.csv", ["item", "krippendorff_alpha_ordinal", "n_units", "target"],
              [["correct", round(stats.krippendorff_alpha(units_c, "ordinal"), 4), len(units_c), st["agreement_target"]],
               ["fit", round(stats.krippendorff_alpha(units_f, "ordinal"), 4), len(units_f), st["agreement_target"]]])

    # supporting: retrieval and MCQ from the one scorer
    rt = scorer.retrieval_table(cfg, "B", "test")
    write_csv(tables / "retrieval_streamB.csv", ["retriever", "n", "R@1", "R@5", "R@10", "NDCG@5", "off_strand@5"],
              [[m, v["n"], *(round(v[k], 4) for k in ("R@1", "R@5", "R@10", "NDCG@5", "off_strand@5"))] for m, v in rt.items()])
    for stream in ("A", "B"):
        mt = scorer.mcq_table(cfg, stream, "test")
        write_csv(tables / f"mcq_stream{stream}.csv", ["system", "n", "accuracy", "unparsed"],
                  [[s, v["n"], round(v["accuracy"], 4), round(v["unparsed"], 4)] for s, v in mt.items()])
    for r in rows:
        print(f"  MAIN vs {r[0]:16s} n={r[1]:3d} diff={r[4]!s:>8} Holm p={r[10]}")
    done("ladder tables written to 06_results/tables", "python 04_src/10_positive_control.py")


if __name__ == "__main__":
    main()
