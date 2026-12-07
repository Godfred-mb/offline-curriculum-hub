"""The one scorer: textbook values, and agreement between tables and a fresh recomputation from the logs."""
import csv
import math
from pathlib import Path

import pytest

import scorer
from common import load_config, read_jsonl

ROOT = Path(__file__).resolve().parents[1]


def test_ndcg_textbook():
    assert scorer.ndcg_at_k(["x", "g", "y"], ["g"], 5) == pytest.approx(1 / math.log2(3))
    assert scorer.ndcg_at_k(["g1", "x", "g2"], ["g1", "g2"], 5) == pytest.approx(1.5 / (1 + 1 / math.log2(3)))
    assert scorer.ndcg_at_k(["x", "y"], ["g"], 5) == 0.0


def test_ndcg_never_exceeds_one_and_bounded_by_hits():
    for ranked, gold in [(["g", "a"], ["g"]), (["a", "b", "g"], ["g", "h"])]:
        v = scorer.ndcg_at_k(ranked, gold, 5)
        assert 0 <= v <= 1
        assert v <= scorer.hit_at_k(ranked, gold, 5)


def test_hit_at_k():
    assert scorer.hit_at_k(["a", "b", "g"], ["g"], 2) == 0.0
    assert scorer.hit_at_k(["a", "b", "g"], ["g"], 3) == 1.0


def test_mcq_correct():
    assert scorer.mcq_correct({"letter": "B", "answer_key": "B"}) == 1
    assert scorer.mcq_correct({"letter": None, "answer_key": "B"}) == 0


@pytest.mark.skipif(not (ROOT / "06_results/tables/retrieval_streamB.csv").exists(), reason="run the pipeline first")
def test_tables_match_scorer():
    cfg = load_config()
    fresh = scorer.retrieval_table(cfg, "B", "test")
    for row in csv.DictReader(open(ROOT / "06_results/tables/retrieval_streamB.csv")):
        assert float(row["R@5"]) == pytest.approx(fresh[row["retriever"]]["R@5"], abs=1e-4)
        assert float(row["NDCG@5"]) == pytest.approx(fresh[row["retriever"]]["NDCG@5"], abs=1e-4)
    fresh_mcq = scorer.mcq_table(cfg, "B", "test")
    for row in csv.DictReader(open(ROOT / "06_results/tables/mcq_streamB.csv")):
        assert float(row["accuracy"]) == pytest.approx(fresh_mcq[row["system"]]["accuracy"], abs=1e-4)
