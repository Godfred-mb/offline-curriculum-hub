"""Generate answers for every system on identical items, from the retrieval logs.

Commands (climb in three steps before any real run):
  python 04_src/05_generate.py --dry-run                # print one prompt and stop
  python 04_src/05_generate.py --limit 10               # first 10 items per system
  python 04_src/05_generate.py                          # full run (cached: safe to stop and resume)
  python 04_src/05_generate.py --systems MAIN L4_rebuilt --stream B
Output: 05_experiments/logs/stream{A,B}_gen_{system}.jsonl  (qid, split, system, answer, refused, cited_ids, letter, ...)
"""
import argparse
import json

from common import ROOT, done, is_demo, load_config, read_jsonl, seed_all, write_jsonl
from generators import Cache, Generator, parse_letter


def build_messages(cfg, item, passages):
    system = cfg["prompt"]["variants"][cfg["prompt"]["variant"]]
    ctx = [{"text": p["text"], "strand": p.get("strand"), "grade": p.get("grade"), "chunk_id": p["chunk_id"]} for p in passages]
    q = item["question"]
    if item["type"] == "mcq":
        labels = item.get("labels") or list("ABCD")[: len(item["options"])]
        q += "\nOptions: " + "  ".join(f"{l}. {o}" for l, o in zip(labels, item["options"])) + "\nReply with: Answer: <letter>"
    user = (("Study materials:\n" + json.dumps(ctx, ensure_ascii=False, indent=0) + "\n\n") if ctx else "") + "Question: " + q
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stream", default="both", choices=["A", "B", "both"])
    ap.add_argument("--systems", nargs="*")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--run", type=int, default=0, help="run index (rated outputs use run 0, greedy)")
    a = ap.parse_args()
    cfg = load_config()
    seed_all(cfg["seed"])
    logs = ROOT / cfg["paths"]["logs"]
    cache = Cache(ROOT / cfg["paths"]["cache"] / "replies.jsonl")
    truth = {}
    if is_demo(cfg):
        truth = {r["qid"]: r for r in read_jsonl(ROOT / cfg["paths"]["synthetic"] / "hidden_truth.jsonl")}
    tau, k = cfg["retrieval"]["tau"], cfg["retrieval"]["k"]
    refusal = cfg["prompt"]["refusal_text"]
    for stream in (["A", "B"] if a.stream == "both" else [a.stream]):
        proc = ROOT / cfg["paths"]["processed"]
        items = read_jsonl(proc / f"stream{stream}_items.jsonl")
        chunks = {c["chunk_id"]: c for c in read_jsonl(proc / f"stream{stream}_chunks.jsonl")}
        if a.limit:
            items = items[: a.limit]
        names = a.systems or [s for s, v in cfg["systems"].items() if v["kind"] in ("generate", "passage", "reference")]
        for sname in names:
            spec = cfg["systems"][sname]
            if stream == "A" and spec["kind"] != "generate":
                continue
            mode = spec.get("retriever", "none")
            rlog = {}
            if mode != "none" and chunks:
                path = logs / f"stream{stream}_retrieval_{mode}.jsonl"
                if not path.exists():
                    continue
                rlog = {r["qid"]: r for r in read_jsonl(path)}
            gen = Generator(cfg["models"]["generators"][spec["generator"]], cfg["models"]["server"], cache, truth) if spec["kind"] == "generate" else None
            rows = []
            for it in items:
                r = rlog.get(it["qid"], {"ranked_ids": [], "best_sem": None})
                ctx_ids = r["ranked_ids"][:k] if mode != "none" else []
                row = {"qid": it["qid"], "split": it["split"], "type": it["type"], "system": sname, "stream": stream,
                       "retriever": mode, "cited_ids": ctx_ids, "best_sem": r["best_sem"], "refused": False,
                       "prompt_variant": cfg["prompt"]["variant"], "run": a.run}
                if spec["kind"] == "reference":
                    row["answer"] = it.get("reference_answer", "")
                elif spec["kind"] == "passage":
                    top = r["ranked_ids"][:1]
                    row["cited_ids"] = top
                    if mode == "strand_rule" and (r["best_sem"] is None or r["best_sem"] < tau):
                        row.update(answer=refusal, refused=True)
                    else:
                        row["answer"] = chunks[top[0]]["text"] if top else refusal
                else:
                    # refusal filter of the baseline (Section 3.6.1): no generation when evidence is weak
                    if mode in ("hybrid_ce", "full") and r["best_sem"] is not None and r["best_sem"] < tau and it["type"] == "open":
                        row.update(answer=refusal, refused=True, model=gen.name, tokens_in=0, tokens_out=0, cached=False)
                    else:
                        msgs = build_messages(cfg, it, [chunks[c] for c in ctx_ids])
                        if a.dry_run:
                            print(json.dumps(msgs, indent=1, ensure_ascii=False)[:3000])
                            print("[dry-run] one prompt printed, nothing sent.")
                            return
                        text, tin, tout, secs, cached = gen.chat(msgs, it, ctx_ids, run=a.run)
                        row.update(answer=text, model=gen.name, tokens_in=tin, tokens_out=tout, gen_seconds=round(secs, 4), cached=cached)
                if it["type"] == "mcq":
                    labels = it.get("labels") or list("ABCD")[: len(it["options"])]
                    row["letter"] = None if row["refused"] else parse_letter(row["answer"], labels)
                    row["answer_key"] = it["answer_key"]
                rows.append(row)
            write_jsonl(logs / f"stream{stream}_gen_{sname}.jsonl", rows)
            hits = f", cache hits {cache.hits}" if gen else ""
            print(f"  Stream {stream}: {sname:16s} {len(rows)} answers{hits}")
    done("generation logs written", "demo: python 04_src/demo_simulate_ratings.py | real: collect ratings with form 07, then 06_rate_import.py")


if __name__ == "__main__":
    main()
