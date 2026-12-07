"""The instrument codebook matches the columns the scripts read and write."""
import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_codebook_matches_rating_sheet_columns():
    spec = importlib.util.spec_from_file_location("sheets", ROOT / "04_src" / "06_make_rating_sheets.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    book = {r["column"] for r in csv.DictReader(open(ROOT / "07_docs/instruments/codebook.csv")) if r["file"] == "ratings.csv"}
    needed = set(m.COLS) - {"question", "answer", "passages_shown_after_step1"}
    assert needed <= book, needed - book


def test_consent_items_present_and_required():
    rows = list(csv.DictReader(open(ROOT / "07_docs/instruments/survey_items.csv", encoding="utf-8")))
    req = {r["item_code"] for r in rows if r["item_code"].startswith("consent") and r["required"] == "yes"}
    assert req == {f"consent{i}" for i in range(1, 6)}
    assert any(r["item_code"] == "share6" and r["required"] == "no" for r in rows)


def test_instrument_files_present():
    names = [p.name for p in (ROOT / "07_docs/instruments").glob("*.docx")]
    assert len(names) == 4
