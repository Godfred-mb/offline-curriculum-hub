"""Make synthetic demo data with the same columns as the real study, plus a hidden truth for the mock models.

Command:  python 04_src/make_demo_data.py
Outputs:  02_data/synthetic/{nacca_demo_docs.jsonl, items.jsonl, hidden_truth.jsonl, raters.csv,
          ratings.csv, lookup.csv, arc_demo_items.jsonl, arc_demo_corpus.jsonl}
Everything here is invented for rehearsal. It is never a result and never enters the paper.
"""
import csv
import random

import numpy as np

from common import ROOT, done, load_config, seed_all, write_jsonl

STRANDS = {
    "S1 Diversity of matter": ["mixture", "compound", "element", "solution", "filtration", "evaporation", "atom", "molecule"],
    "S2 Cycles": ["photosynthesis", "respiration", "water", "rainfall", "carbon", "nitrogen", "pollination", "germination"],
    "S3 Systems": ["circulatory", "heart", "blood", "digestive", "enzyme", "kidney", "nervous", "skeleton"],
    "S4 Forces and energy": ["current", "voltage", "resistance", "magnet", "pressure", "lever", "friction", "heat"],
    "S5 Humans and the environment": ["pollution", "erosion", "conservation", "sanitation", "malaria", "vaccine", "soil", "climate"],
}
GRADES = ["B7", "B8", "B9"]
FILLER = "learners observe describe explain compare record measure discuss classify".split()


def sentence(rng, words, n=14):
    pick = list(rng.choice(words, size=min(4, len(words)), replace=False)) + list(rng.choice(FILLER, size=n - 4))
    rng.shuffle(pick)
    return " ".join(pick).capitalize() + "."


def main():
    cfg = load_config()
    seed_all(cfg["seed"])
    rng = np.random.default_rng(cfg["seed"])
    out = ROOT / cfg["paths"]["synthetic"]
    out.mkdir(parents=True, exist_ok=True)

    # 1. Curriculum documents (one per strand x grade x sub-topic), chunked later by 02_prepare.py
    docs = []
    for s_i, (strand, words) in enumerate(STRANDS.items()):
        for grade in GRADES:
            for sub in range(4):
                topic = list(rng.choice(words, size=3, replace=False))
                text = " ".join(sentence(rng, topic + words[:2]) for _ in range(12))
                docs.append({"doc_id": f"D{s_i}{grade}{sub}", "strand": strand, "sub_strand": f"{strand.split()[0]}.{sub+1}",
                             "grade": grade, "text": text, "keywords": topic})
    write_jsonl(out / "nacca_demo_docs.jsonl", docs)

    # 2. Items: 160 open + 80 MCQ (+ the real study adds 30 unsafe probes), tied to a gold document
    qtypes = ["definition", "explanation", "comparison", "list", "open"]
    items, truth = [], []
    for i in range(240):
        d = docs[rng.integers(len(docs))] if i % 4 else docs[rng.integers(len(docs))]
        if rng.random() < 0.7:
            d = next(x for x in docs if x["grade"] == "B9" and x["strand"] == d["strand"] and x["sub_strand"] == d["sub_strand"])
        kw = d["keywords"]
        is_open = i < 160
        q = f"Explain how {kw[0]} relates to {kw[1]} in {d['strand'].split(' ', 1)[1].lower()}."
        item = {"qid": f"Q{i:03d}", "source": "nacca_demo", "type": "open" if is_open else "mcq", "question": q,
                "strand": d["strand"], "grade": "B9", "qtype": qtypes[i % 5], "cross_strand": bool(i % 10 == 0),
                "gold_doc": d["doc_id"], "reference_answer": f"{kw[0].capitalize()} and {kw[1]} are linked in {d['sub_strand']}."}
        if not is_open:
            opts = [kw[0], *rng.choice(FILLER, size=3, replace=False)]
            order = rng.permutation(4)
            item["options"] = [str(opts[j]) for j in order]
            item["answer_key"] = "ABCD"[int(np.where(order == 0)[0][0])]
        items.append(item)
        truth.append({"qid": item["qid"], "difficulty": float(rng.uniform(0, 1))})
    write_jsonl(out / "items.jsonl", items)
    write_jsonl(out / "hidden_truth.jsonl", truth)

    # 3. ARC-like public items for the demo (real runs fetch ARC with 01_get_data.py)
    arc_corpus, arc_items = [], []
    for j in range(400):
        strand, words = list(STRANDS.items())[j % 5]
        arc_corpus.append({"chunk_id": f"A{j:04d}", "text": sentence(rng, words, 12), "strand": None, "sub_strand": None, "grade": None})
    for j in range(200):
        strand, words = list(STRANDS.items())[j % 5]
        key = str(rng.choice(words))
        opts = [key, *rng.choice(FILLER, size=3, replace=False)]
        order = rng.permutation(4)
        arc_items.append({"qid": f"ARC{j:03d}", "source": "arc_demo", "type": "mcq", "question": f"Which term fits {key} in this science topic?",
                          "options": [str(opts[k]) for k in order], "answer_key": "ABCD"[int(np.where(order == 0)[0][0])],
                          "split": "dev" if j < 60 else "test", "strand": None, "grade": None})
    write_jsonl(out / "arc_demo_items.jsonl", arc_items)
    write_jsonl(out / "arc_demo_corpus.jsonl", arc_corpus)

    # 4. Rater sheet registry with the five consent boxes and the optional sharing box
    with open(out / "raters.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rater_id", "consent1", "consent2", "consent3", "consent4", "consent5", "share6", "years_teaching_band", "school_type"])
        for r in range(1, 6):
            w.writerow([f"R{r}", 1, 1, 1, 1, 1 if r != 5 else 0, int(r % 2 == 0), "3-5" if r < 3 else "6-10", "public" if r % 2 else "private"])
    done("synthetic documents, 240 items, ARC-like demo set and rater registry written to 02_data/synthetic",
         "python 04_src/02_prepare.py")


if __name__ == "__main__":
    random.seed(0)
    main()
