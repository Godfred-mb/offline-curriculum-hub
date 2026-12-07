"""Prepare passages and items for both streams.

Stream A (method check): ARC questions + ARC corpus passages (no curriculum tags).
Stream B (claim): NaCCA curriculum text cut into tagged passages + teacher-written items.

Command:  python 04_src/02_prepare.py
Outputs:  02_data/processed/streamA_{chunks,items}.jsonl, 02_data/processed/streamB_{chunks,items}.jsonl
Real mode inputs: 02_data/raw/arc/*.parquet, 02_data/raw/nacca/*.txt + 02_data/raw/nacca/tags.csv
                  (file,strand,sub_strand,grade), 02_data/human/items.csv (form 08 export).
"""
import csv
import glob
import json
import sys
import zipfile
from pathlib import Path

from common import ROOT, done, is_demo, load_config, read_jsonl, seed_all, tokens, write_jsonl


def chunk_text(text, size, overlap):
    words = text.split()
    step = max(1, size - overlap)
    out = []
    for start in range(0, max(1, len(words)), step):
        piece = words[start:start + size]
        if piece:
            out.append(" ".join(piece))
        if start + size >= len(words):
            break
    return out


def stream_b(cfg):
    r = cfg["retrieval"]
    chunks, items = [], []
    if is_demo(cfg):
        docs = read_jsonl(ROOT / cfg["paths"]["synthetic"] / "nacca_demo_docs.jsonl")
        raw_items = read_jsonl(ROOT / cfg["paths"]["synthetic"] / "items.jsonl")
        size = max(20, r["chunk_tokens"] // 4)      # demo documents are short: scale the window, keep the overlap ratio
        ov = int(size * r["chunk_overlap"] / r["chunk_tokens"])
    else:
        tag_file = ROOT / cfg["data"]["nacca_text_dir"] / "tags.csv"
        if not tag_file.exists():
            sys.exit(f"Missing {tag_file}. Create it with columns file,strand,sub_strand,grade (see Appendix A, A7).")
        docs = []
        for row in csv.DictReader(open(tag_file, encoding="utf-8")):
            text = (ROOT / cfg["data"]["nacca_text_dir"] / row["file"]).read_text(encoding="utf-8")
            docs.append({"doc_id": Path(row["file"]).stem, "text": text, **{k: row[k] for k in ("strand", "sub_strand", "grade")}})
        raw_items = list(csv.DictReader(open(ROOT / cfg["paths"]["human"] / "items.csv", encoding="utf-8")))
        size, ov = r["chunk_tokens"], r["chunk_overlap"]
    doc_chunks = {}
    for d in docs:
        for j, piece in enumerate(chunk_text(d["text"], size, ov)):
            cid = f"{d['doc_id']}_c{j:03d}"
            chunks.append({"chunk_id": cid, "doc_id": d["doc_id"], "text": piece, "strand": d["strand"],
                           "sub_strand": d["sub_strand"], "grade": d["grade"]})
            doc_chunks.setdefault(d["doc_id"], []).append((cid, piece))
    sub_of = {d["doc_id"]: d["sub_strand"] for d in docs}
    for it in raw_items:
        it = dict(it)
        if is_demo(cfg):
            kw = set(tokens(it["question"]))
            gold = [cid for cid, t in doc_chunks[it["gold_doc"]] if kw & set(tokens(t))] or [doc_chunks[it["gold_doc"]][0][0]]
            it["gold_ids"] = gold
            it["sub_strand"] = sub_of[it["gold_doc"]]
        else:
            it["gold_ids"] = [g.strip() for g in it.get("gold_ids", "").split("|") if g.strip()]   # from forms 08 and 09
            if it.get("options"):
                it["options"] = it["options"].split("|")
        items.append(it)
    rel = ROOT / cfg["paths"]["human"] / "relevance.csv"          # form 09: two judges, score 2 = answers the question
    if rel.exists() and not is_demo(cfg):
        votes = {}
        for row in csv.DictReader(open(rel, encoding="utf-8")):
            votes.setdefault((row["qid"], row["passage_id"]), []).append(int(row["relevance_0_2"]))
        for it in items:
            extra = [pid for (q, pid), v in votes.items() if q == it["qid"] and sum(x == 2 for x in v) * 2 > len(v)]
            it["gold_ids"] = sorted(set(it["gold_ids"]) | set(extra))
    return chunks, items


def stream_a(cfg):
    if is_demo(cfg):
        return read_jsonl(ROOT / cfg["paths"]["synthetic"] / "arc_demo_corpus.jsonl"), read_jsonl(ROOT / cfg["paths"]["synthetic"] / "arc_demo_items.jsonl")
    import pandas as pd  # pyarrow needed for parquet (requirements-extra.txt)
    items = []
    for c in cfg["data"]["arc_configs"]:
        for split, tag in [("validation", "dev"), ("test", "test")]:
            df = pd.read_parquet(ROOT / cfg["paths"]["raw"] / "arc" / f"{c}_{split}.parquet")
            for _, row in df.iterrows():
                labels = list(row["choices"]["label"])
                items.append({"qid": row["id"], "source": c, "type": "mcq", "question": row["question"],
                              "options": list(row["choices"]["text"]), "labels": labels, "answer_key": row["answerKey"],
                              "split": tag, "strand": None, "grade": None})
    chunks = []
    z = ROOT / cfg["paths"]["raw"] / "arc" / "ARC-V1-Feb2018.zip"
    if z.exists():   # sample the 14M-sentence corpus so a laptop can index it (sample size is logged)
        import random
        rng = random.Random(cfg["seed"])
        with zipfile.ZipFile(z) as zf:
            name = next(n for n in zf.namelist() if n.endswith("ARC_Corpus.txt"))
            with zf.open(name) as f:
                for i, line in enumerate(f):
                    if rng.random() < 0.01:
                        chunks.append({"chunk_id": f"A{i}", "text": line.decode("utf-8", "ignore").strip(), "strand": None, "grade": None})
        print(f"  ARC corpus sample: {len(chunks)} sentences (1%, seed {cfg['seed']})")
    else:
        print("  ARC corpus zip not found: Stream A runs without retrieval passages. Use --arc-corpus in 01_get_data.py.")
    return chunks, items


def main():
    cfg = load_config()
    seed_all(cfg["seed"])
    out = ROOT / cfg["paths"]["processed"]
    a_chunks, a_items = stream_a(cfg)
    b_chunks, b_items = stream_b(cfg)
    write_jsonl(out / "streamA_chunks.jsonl", a_chunks)
    write_jsonl(out / "streamA_items.jsonl", a_items)
    write_jsonl(out / "streamB_chunks.jsonl", b_chunks)
    write_jsonl(out / "streamB_items.jsonl", b_items)
    print(f"  Stream A: {len(a_items)} items, {len(a_chunks)} passages. Stream B: {len(b_items)} items, {len(b_chunks)} passages.")
    done("passages and items prepared in 02_data/processed", "python 04_src/03_split.py")


if __name__ == "__main__":
    main()
