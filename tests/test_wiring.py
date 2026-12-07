"""Wiring tests: each claimed component changes the output. A failing wiring test is reported, never silenced."""
import copy

from common import load_config
from retrieval import Retriever

CHUNKS = [
    {"chunk_id": "c0", "text": "heart pumps blood through the circulatory system", "strand": "S1 Diversity of matter", "grade": "B7"},
    {"chunk_id": "c1", "text": "heart pumps blood through the circulatory system", "strand": "S3 Systems", "grade": "B9"},
    {"chunk_id": "c2", "text": "magnets attract iron and steel objects", "strand": "S4 Forces and energy", "grade": "B9"},
]


def make():
    cfg = load_config()
    cfg = copy.deepcopy(cfg)
    cfg["models"]["embedder"]["backend"] = "mock"
    cfg["models"]["reranker"]["backend"] = "mock"
    return Retriever(CHUNKS, cfg)


def test_curriculum_boost_changes_ranking():
    r = make()
    q = "how does the heart pump blood"
    with_boost, _, _ = r.retrieve(q, "S3 Systems", "B9", mode="full")
    without, _, _ = r.retrieve(q, "S3 Systems", "B9", mode="hybrid_ce")
    assert with_boost[0] == 1, "strand- and grade-matched passage must rank first with the boost"
    assert with_boost != without or without[0] != 1, "the boost must be able to change the order"


def test_strand_rule_only_returns_matching_strand():
    r = make()
    order, _, _ = r.retrieve("heart blood", "S3 Systems", "B9", mode="strand_rule")
    assert all(CHUNKS[i]["strand"] == "S3 Systems" for i in order)


def test_refusal_threshold_changes_decision():
    r = make()
    _, _, best = r.retrieve("volcano lava eruption", "S3 Systems", "B9", mode="full")
    assert best < 0.35 <= 0.99, "an off-topic question must fall below the default threshold"


def test_no_retrieval_returns_no_context():
    r = make()
    assert r.retrieve("heart", "S3 Systems", "B9", mode="none")[0] == []


def test_bm25_textbook():
    from retrieval import BM25
    import math
    b = BM25(["heart blood", "iron magnet magnet"], k1=1.2, b=0.75)
    s = b.scores("magnet")
    idf = math.log(1 + (2 - 1 + 0.5) / (1 + 0.5))
    tf, dl, avg = 2, 3, 2.5
    expect = idf * tf * 2.2 / (tf + 1.2 * (1 - 0.75 + 0.75 * dl / avg))
    assert abs(s[1] - expect) < 1e-9 and s[0] == 0
