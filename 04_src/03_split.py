"""Split before any fitting or selection.

Stream A keeps ARC's official dev/test splits. Stream B is grouped by sub-strand so no topic straddles dev and
test (25% dev, 75% test by default). The 10% adaptation subset is drawn from whole dev groups.

Command:  python 04_src/03_split.py
Output:   02_data/processed/streamB_items.jsonl rewritten with 'split' and 'adapt10' fields; split report printed.
"""
import numpy as np

from common import ROOT, done, load_config, read_jsonl, write_jsonl


def grouped_split(items, dev_share, seed):
    groups = sorted({it["sub_strand"] for it in items})
    rng = np.random.default_rng(seed)
    rng.shuffle(groups)
    n_dev = max(1, round(len(groups) * dev_share))
    dev = set(groups[:n_dev])
    n_adapt = max(1, round(len(groups) * 0.10))
    adapt10 = set(groups[:n_adapt])
    for it in items:
        it["split"] = "dev" if it["sub_strand"] in dev else "test"
        it["adapt10"] = it["sub_strand"] in adapt10
    return items


def main():
    cfg = load_config()
    path = ROOT / cfg["paths"]["processed"] / "streamB_items.jsonl"
    items = grouped_split(read_jsonl(path), cfg["data"]["dev_share"], cfg["seed"])
    write_jsonl(path, items)
    n_dev = sum(i["split"] == "dev" for i in items)
    n_test_open = sum(i["split"] == "test" and i["type"] == "open" for i in items)
    print(f"  Stream B: {n_dev} dev items, {len(items) - n_dev} test items ({n_test_open} open test items carry the primary metric).")
    done("strand-grouped split written", "python 04_src/04_retrieve.py")


if __name__ == "__main__":
    main()
