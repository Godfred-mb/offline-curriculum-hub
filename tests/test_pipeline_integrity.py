"""Leakage and identical-instance checks on the processed data and logs (run after the pipeline)."""
from collections import defaultdict
from pathlib import Path

import pytest

from common import read_jsonl

ROOT = Path(__file__).resolve().parents[1]
ITEMS = ROOT / "02_data/processed/streamB_items.jsonl"
LOGS = ROOT / "05_experiments/logs"


@pytest.mark.skipif(not ITEMS.exists(), reason="run the pipeline first")
def test_no_sub_strand_straddles_splits():
    split_of = defaultdict(set)
    for it in read_jsonl(ITEMS):
        split_of[it["sub_strand"]].add(it["split"])
    assert all(len(v) == 1 for v in split_of.values())


@pytest.mark.skipif(not (LOGS / "streamB_gen_MAIN.jsonl").exists(), reason="run the pipeline first")
def test_identical_items_for_every_system():
    sets = {p.name: {r["qid"] for r in read_jsonl(p)} for p in LOGS.glob("streamB_gen_*.jsonl")}
    first = next(iter(sets.values()))
    assert all(s == first for s in sets.values()), "every system must answer the same items"


@pytest.mark.skipif(not (LOGS / "streamB_gen_MAIN.jsonl").exists(), reason="run the pipeline first")
def test_rated_answers_use_greedy_run_zero():
    assert all(r["run"] == 0 for r in read_jsonl(LOGS / "streamB_gen_MAIN.jsonl"))
