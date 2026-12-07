"""Decision and data rules the study depends on."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace(".py", ""), ROOT / "04_src" / name)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


imp = load("07_rate_import.py")


def test_consent_rule_drops_unticked_rater():
    rows = [{"rater_id": "R1", **{f"consent{i}": "1" for i in range(1, 6)}, "share6": "0"},
            {"rater_id": "R2", **{f"consent{i}": "1" for i in range(1, 5)}, "consent5": "0", "share6": "1"}]
    keep, dropped = imp.consenting_raters(rows)
    assert list(keep) == ["R1"] and dropped == ["R2"]


def test_share6_never_drops_a_rater():
    rows = [{"rater_id": "R1", **{f"consent{i}": "1" for i in range(1, 6)}, "share6": "0"}]
    keep, _ = imp.consenting_raters(rows)
    assert "R1" in keep and keep["R1"]["share6"] is False


def test_partial_consent_columns_refused():
    with pytest.raises(SystemExit):
        imp.consenting_raters([{"rater_id": "R1", "consent1": "1", "consent2": "1"}])


def test_letter_parser():
    from generators import parse_letter
    assert parse_letter("Answer: C", list("ABCD")) == "C"
    assert parse_letter("I think (b) is right", list("ABCD")) == "B"
    assert parse_letter("no idea", list("ABCD")) is None


def test_ari_increases_with_long_words():
    from common import ari
    assert ari("Photosynthesis transforms electromagnetic radiation.") > ari("Cats sit. Dogs run.")
