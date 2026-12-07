"""The health logger writes complete rows anywhere and never needs Pi-only tools to run."""
import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("health_log", ROOT / "hub" / "health_log.py")
hl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hl)


def test_rows_have_all_columns(tmp_path):
    out = tmp_path / "h.csv"
    for _ in range(2):
        hl.append_row(out, hl.sample("TEST-01"))
    rows = list(csv.DictReader(open(out)))
    assert len(rows) == 2
    assert list(rows[0].keys()) == hl.COLS
    assert rows[0]["device_id"] == "TEST-01"


def test_throttle_flags_decode(monkeypatch):
    monkeypatch.setattr(hl, "_vcgencmd", lambda arg: "throttled=0x50005")
    hx, uv, th = hl.read_throttled()
    assert (hx, uv, th) == ("0x50005", 1, 1)
    monkeypatch.setattr(hl, "_vcgencmd", lambda arg: "throttled=0x0")
    assert hl.read_throttled() == ("0x0", 0, 0)
