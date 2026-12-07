"""The hub web app and the real-mode device harness, run locally with the mock model (no Pi needed)."""
import importlib.util
import json
import sqlite3
import sys
import threading
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not (ROOT / "02_data/processed/streamB_chunks.jsonl").exists(), reason="run the pipeline first")


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def hub(tmp_path_factory):
    app = load(ROOT / "hub" / "app.py", "hubapp")
    db = tmp_path_factory.mktemp("hub") / "log.sqlite"
    srv = app.serve("MAIN", 0, "127.0.0.1", db)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", db
    srv.shutdown()


def test_ask_returns_answer_and_logs_no_question_text(hub):
    url, db = hub
    req = urllib.request.Request(url + "/ask", data=json.dumps({"question": "How does the heart pump blood?", "strand": "S3 Systems"}).encode(),
                                 headers={"Content-Type": "application/json"})
    out = json.loads(urllib.request.urlopen(req, timeout=60).read())
    assert "answer" in out and isinstance(out["cited_ids"], list)
    rows = sqlite3.connect(db).execute("select * from log").fetchall()
    assert rows and not any("heart" in str(c) for r in rows for c in r)
    cols = [d[1] for d in sqlite3.connect(db).execute("pragma table_info(log)").fetchall()]
    assert cols[:4] == ["t", "phase", "system", "model"]
    assert rows[0][1] == "alpha" and rows[0][2] == "MAIN" and rows[0][3]


def test_form_page_served(hub):
    url, _ = hub
    assert b"Basic 9 Science helper" in urllib.request.urlopen(url, timeout=30).read()


def test_device_harness_real_mode(hub, tmp_path):
    url, _ = hub
    sys.path.insert(0, str(ROOT / "04_src"))
    bench = load(ROOT / "04_src" / "08_device_bench.py", "bench")
    from common import load_config, read_jsonl
    cfg = load_config()
    cfg["device"]["runs_per_item"], cfg["device"]["warmup"] = 1, 1
    items = [i for i in read_jsonl(ROOT / "02_data/processed/streamB_items.jsonl") if i["type"] == "open"][:4]
    rows = bench.real_rows(cfg, url, 2, items)
    assert len(rows) == 4 and all(r["ok"] for r in rows)
    meter = tmp_path / "meter.csv"
    t0, t1 = min(r["t0"] for r in rows) - 1, max(r["t1"] for r in rows) + 1
    meter.write_text("time_s,voltage_v,current_a\n" + "\n".join(f"{t0 + i * (t1 - t0) / 20},5.0,1.0" for i in range(21)))
    rows = bench.add_energy(rows, meter, cfg["device"]["meter_csv_columns"])
    assert all(r["energy_j"] > 0 for r in rows)   # 5 W over the batch window, shared across answers
