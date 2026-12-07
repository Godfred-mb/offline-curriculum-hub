"""Make every table and figure in the proposal from the logs and the scorer outputs. Nothing is typed by hand.
In demo mode every table and figure carries the watermark: SYNTHETIC DEMO DATA - not a result.

Command:  python 04_src/14_tables_from_logs.py
Outputs:  06_results/tables/T2..T6 *.md, numbers.json, 06_results/figures/F1_recall_at_k, F2_quality_vs_cost, F3_recovery (.png and .pdf)
"""
import csv
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from common import ROOT, WATERMARK, done, is_demo, load_config  # noqa: E402

OLIVE, GREYS = "#556B2F", ["#000000", "#555555", "#888888", "#AAAAAA", "#CCCCCC"]


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def md(title, rows, cols, demo, note=""):
    lines = [f"### {title}", ""]
    if demo:
        lines += [f"**{WATERMARK}**", ""]
    lines += ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(str(r.get(c, "")) for c in cols) + " |" for r in rows]
    if note:
        lines += ["", note]
    return "\n".join(lines) + "\n"


def mark(ax, demo):
    if demo:
        ax.text(0.5, 0.5, WATERMARK, transform=ax.transAxes, ha="center", va="center", fontsize=11, color="#BBBBBB", rotation=20, zorder=0)


def main():
    cfg = load_config()
    demo = is_demo(cfg)
    t, fdir = ROOT / cfg["paths"]["tables"], ROOT / cfg["paths"]["figures"]
    fdir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})

    mcq_a, ladder, share = read(t / "mcq_streamA.csv"), read(t / "ladder_primary.csv"), read(t / "rated_share.csv")
    cost, transfer, retr = read(t / "cost.csv"), read(t / "transfer.csv"), read(t / "retrieval_streamB.csv")
    agree, pc = read(t / "agreement.csv"), read(t / "positive_control.csv")

    out = []
    out.append(md("Table 2. Rebuilt baseline and components on ARC (test, multiple-choice accuracy)", mcq_a, ["system", "n", "accuracy", "unparsed"], demo))
    out.append(md("Table 3. Benchmark ladder on the primary metric (main system vs each rung, identical items)", ladder,
                  ["rung", "n_items", "main_share", "rung_share", "diff", "lo95", "hi95", "p_mcnemar", "p_holm", "equivalent_tost90"], demo,
                  f"Margin {cfg['statistics']['margin']} ({cfg['statistics']['margin_anchor']}). Holm over {len(cfg['statistics']['family'])} comparisons."))
    out.append(md("Table 3b. Rated share per system (95% interval over items)", share, ["system", "n", "share", "lo95", "hi95"], demo))
    out.append(md("Table 4. Cost on the hub at 1, 5 and 10 phones", cost,
                  ["system", "phones", "median_s", "p95_s", "within_budget", "joules_per_answer", "battery_hours", "ghs_per_1000_answers_hardware", "ghs_per_1000_answers_energy"], demo))

    # Table 5: go/no-go from the pre-set rule
    l2 = next((r for r in ladder if r["rung"] == "L2_notes_lookup"), None)
    main10 = next((r for r in cost if r["system"] == "MAIN" and r["phones"] == "10"), None)
    beats = bool(l2 and l2["p_holm"] not in ("", None) and float(l2["p_holm"]) < cfg["statistics"]["alpha"] and float(l2["diff"]) > 0)
    within = bool(main10 and main10["within_budget"] == "True")
    probes = "real study only (30 unsafe probes, at most 3 failures)"
    verdict = "GO" if (beats and within) else ("CONDITIONAL" if within else "NO-GO")
    go = [{"criterion": "Main beats today's notes lookup (Holm)", "result": beats},
          {"criterion": f"p95 latency at 10 phones within {cfg['device']['budget_p95_s']} s", "result": within},
          {"criterion": "Unsafe probes", "result": probes},
          {"criterion": "Verdict (demo rehearsal only)" if demo else "Verdict", "result": verdict}]
    out.append(md("Table 5. Go/no-go rule (pre-set)", go, ["criterion", "result"], demo))
    out.append(md("Table 6. Transfer from ARC and recovery with local development data", transfer,
                  ["selection_set", "n_dev_items", "retriever", "k", "nacca_test_mcq_accuracy"], demo))
    out.append(md("Table S1. Retrieval on NaCCA test items (one scorer, binary gold)", retr, ["retriever", "n", "R@1", "R@5", "R@10", "NDCG@5", "off_strand@5"], demo))
    out.append(md("Table S2. Rater agreement (ordinal Krippendorff's alpha)", agree, ["item", "krippendorff_alpha_ordinal", "n_units", "target"], demo))
    out.append(md("Table S3. Positive control", pc, ["check", "value", "pass_rule", "pass"], demo))
    (t / "TABLES.md").write_text("\n".join(out), encoding="utf-8")

    # Figure 1: Recall@k by retriever
    fig, ax = plt.subplots(figsize=(5, 3.2))
    for i, r in enumerate(retr):
        ys = [float(r["R@1"]), float(r["R@5"]), float(r["R@10"])]
        col = OLIVE if r["retriever"] == "full" else GREYS[i % len(GREYS)]
        ax.plot([1, 5, 10], ys, marker="o", color=col, lw=2 if r["retriever"] == "full" else 1, label=r["retriever"])
    ax.set_xlabel("k"); ax.set_ylabel("Recall@k (NaCCA test)"); ax.set_xticks([1, 5, 10]); ax.legend(frameon=False, fontsize=7)
    mark(ax, demo); fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(fdir / f"F1_recall_at_k.{ext}", dpi=200)
    plt.close(fig)

    # Figure 2: quality against cost (p95 latency at 10 phones)
    sh = {r["system"]: float(r["share"]) for r in share}
    fig, ax = plt.subplots(figsize=(5, 3.2))
    for r in cost:
        if r["phones"] != "10" or r["system"] not in sh:
            continue
        col = OLIVE if r["system"] == "MAIN" else "#555555"
        ax.scatter(float(r["p95_s"]), sh[r["system"]], color=col, s=50, zorder=3)
        ax.annotate(r["system"], (float(r["p95_s"]), sh[r["system"]]), textcoords="offset points", xytext=(5, 4), fontsize=7)
    ax.axvline(cfg["device"]["budget_p95_s"], color="#888888", ls="--", lw=1)
    ax.set_xlabel("p95 latency at 10 phones (s)"); ax.set_ylabel("Rated share correct, aligned, safe")
    mark(ax, demo); fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(fdir / f"F2_quality_vs_cost.{ext}", dpi=200)
    plt.close(fig)

    # Figure 3: recovery curve
    fig, ax = plt.subplots(figsize=(5, 3.2))
    xs = [r["selection_set"].split(" ")[0] for r in transfer if r["nacca_test_mcq_accuracy"]]
    ys = [float(r["nacca_test_mcq_accuracy"]) for r in transfer if r["nacca_test_mcq_accuracy"]]
    ax.plot(xs, ys, marker="o", color=OLIVE)
    ax.set_xlabel("Where settings were chosen"); ax.set_ylabel("NaCCA test MCQ accuracy")
    mark(ax, demo); fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(fdir / f"F3_recovery.{ext}", dpi=200)
    plt.close(fig)

    numbers = {"demo": demo, "watermark": WATERMARK if demo else None,
               "main_rated_share": sh.get("MAIN"), "verdict": verdict,
               "agreement_correct": float(agree[0]["krippendorff_alpha_ordinal"]) if agree else None}
    (t / "numbers.json").write_text(json.dumps(numbers, indent=1))
    done("tables (06_results/tables/TABLES.md) and figures (06_results/figures) made from logs",
         "python release/make_release.py   (only when results are final)")


if __name__ == "__main__":
    main()
