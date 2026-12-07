"""Positive control: the evaluation must detect an effect of the margin's size before any null verdict is printed.

(1) Planted effect: simulated paired outcomes with a known gain (statistics.positive_control) on n items.
    Reports how often exact McNemar detects it, raw and at the strictest Holm step (alpha / family size).
(2) Degraded copy: the main system with random off-strand passages must score lower on Stream B test MCQ items.

Command:  python 04_src/10_positive_control.py
Output:   06_results/tables/positive_control.csv
"""
import csv

import numpy as np

import scorer
import stats
from common import ROOT, done, is_demo, load_config, read_jsonl
from generators import Cache, Generator, parse_letter


def planted(pc, alpha, m, seed):
    rng = np.random.default_rng(seed)
    n, p0, d, g = pc["n_items"], pc["base_share"], pc["discordance"], pc["planted_gain"]
    p10, p01 = d / 2 + g / 2, d / 2 - g / 2           # main-only and rung-only right
    hits_raw = hits_holm = 0
    for _ in range(pc["sims"]):
        u = rng.random(n)
        rung = (rng.random(n) < p0).astype(int)
        main = rung.copy()
        main[(u < p10)] = 1
        main[(u >= p10) & (u < p10 + p01)] = 0
        rung[(u < p10)] = 0
        rung[(u >= p10) & (u < p10 + p01)] = 1
        _, _, p = stats.mcnemar_exact(main, rung)
        hits_raw += p < alpha
        hits_holm += p < alpha / m
    return hits_raw / pc["sims"], hits_holm / pc["sims"]


def degraded(cfg):
    proc = ROOT / cfg["paths"]["processed"]
    items = [i for i in read_jsonl(proc / "streamB_items.jsonl") if i["split"] == "test" and i["type"] == "mcq"]
    chunks = read_jsonl(proc / "streamB_chunks.jsonl")
    truth = {r["qid"]: r for r in read_jsonl(ROOT / cfg["paths"]["synthetic"] / "hidden_truth.jsonl")} if is_demo(cfg) else {}
    gen = Generator(cfg["models"]["generators"]["main"], cfg["models"]["server"], Cache(ROOT / cfg["paths"]["cache"] / "replies.jsonl"), truth)
    rng = np.random.default_rng(cfg["seed"])
    rows = []
    for it in items:
        off = [c for c in chunks if c["strand"] != it["strand"]]
        ctx = [off[j] for j in rng.choice(len(off), size=cfg["retrieval"]["k"], replace=False)]
        labels = it.get("labels") or list("ABCD")[: len(it["options"])]
        q = it["question"] + "\nOptions: " + "  ".join(f"{l}. {o}" for l, o in zip(labels, it["options"])) + "\nReply with: Answer: <letter>"
        msgs = [{"role": "system", "content": cfg["prompt"]["variants"][cfg["prompt"]["variant"]]},
                {"role": "user", "content": "Study materials:\n" + "\n".join(c["text"] for c in ctx) + "\n\nQuestion: " + q}]
        text, *_ = gen.chat(msgs, it, [c["chunk_id"] for c in ctx], run=991)
        rows.append({"letter": parse_letter(text, labels), "answer_key": it["answer_key"]})
    acc_deg = float(np.mean([scorer.mcq_correct(r) for r in rows]))
    acc_main = scorer.mcq_table(cfg, "B", "test").get("MAIN", {}).get("accuracy", float("nan"))
    return acc_main, acc_deg


def main():
    cfg = load_config()
    st = cfg["statistics"]
    raw, holm_rate = planted(st["positive_control"], st["alpha"], len(st["family"]), cfg["seed"])
    acc_main, acc_deg = degraded(cfg)
    out = ROOT / cfg["paths"]["tables"] / "positive_control.csv"
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["check", "value", "pass_rule", "pass"])
        w.writerow(["planted 10-point gain detected (raw alpha)", round(raw, 3), ">= 0.80", raw >= 0.80])
        w.writerow(["planted gain detected at strictest Holm step", round(holm_rate, 3), "report", ""])
        w.writerow(["MCQ accuracy, main system", round(acc_main, 4), "", ""])
        w.writerow(["MCQ accuracy, degraded copy (off-strand passages)", round(acc_deg, 4), "lower than main", acc_deg < acc_main])
    print(f"  planted gain detected in {raw:.0%} of simulations (raw), {holm_rate:.0%} at alpha/{len(st['family'])}.")
    print(f"  degraded copy MCQ accuracy {acc_deg:.3f} vs main {acc_main:.3f}.")
    if raw < 0.80:
        print("  WARNING: the planned test cannot reliably detect the margin. Raise n or review the margin with your supervisor BEFORE rating.")
    done("positive control written", "python 04_src/11_transfer.py")


if __name__ == "__main__":
    main()
