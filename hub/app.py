"""Offline hub web app (Python standard library only). Phones join the Pi's hotspot and open http://<hub-ip>:8000.

  python hub/app.py --system MAIN --port 8000

POST /ask  {"question": "...", "strand": "S3 Systems"}  ->  {"answer", "cited_ids", "refused", "seconds"}
GET  /     a one-page form for phones
Logs: hub/hub_log.sqlite holds system metrics only (time, phase, system, model, seconds, tokens, refused, cited ids).
No question text is stored. phase marks alpha and beta rows as testing data. Only phase "measure" rows can enter results.
"""
import argparse
import json
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "04_src"))

from common import load_config, read_jsonl  # noqa: E402
from generators import Cache, Generator  # noqa: E402
from retrieval import Retriever  # noqa: E402

PAGE = """<!doctype html><html><head><meta name=viewport content="width=device-width,initial-scale=1">
<title>Science helper</title></head><body style="font-family:sans-serif;max-width:40em;margin:1em auto">
<h2>Basic 9 Science helper (offline)</h2><form id=f><select id=s>{opts}</select><br><br>
<textarea id=q rows=4 style="width:100%" placeholder="Type your science question"></textarea><br>
<button>Ask</button></form><p id=a></p><script>
document.getElementById('f').onsubmit=async e=>{{e.preventDefault();document.getElementById('a').innerText='Thinking...';
let r=await fetch('/ask',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{question:q.value,strand:s.value}})}});
let j=await r.json();document.getElementById('a').innerText=j.answer;}}</script></body></html>"""


class Hub:
    def __init__(self, system, db_path, phase="alpha"):
        self.cfg = load_config()
        self.system, self.phase = system, phase
        spec = self.cfg["systems"][system]
        proc = ROOT / self.cfg["paths"]["processed"]
        self.chunks = read_jsonl(proc / "streamB_chunks.jsonl")
        self.ret = Retriever(self.chunks, self.cfg)
        self.mode = spec["retriever"]
        self.model = str(self.cfg["models"]["generators"][spec["generator"]])
        self.gen = Generator(self.cfg["models"]["generators"][spec["generator"]], self.cfg["models"]["server"],
                             Cache(ROOT / self.cfg["paths"]["cache"] / "hub_replies.jsonl"))
        self.strands = sorted({c["strand"] for c in self.chunks})
        self.lock = threading.Lock()
        self.db = sqlite3.connect(db_path, check_same_thread=False)
        self.db.execute("create table if not exists log(t real, phase text, system text, model text, seconds real, tokens_out int, refused int, cited text)")

    def answer(self, question, strand):
        t0 = time.perf_counter()
        order, _, best = self.ret.retrieve(question, strand, self.cfg["data"]["grade"], mode=self.mode)
        ids = [self.chunks[i]["chunk_id"] for i in order[: self.cfg["retrieval"]["k"]]]
        refusal = self.cfg["prompt"]["refusal_text"]
        if best is not None and best < self.cfg["retrieval"]["tau"]:
            text, tout, refused = refusal, 0, True
        else:
            ctx = "\n".join(self.chunks[i]["text"] for i in order[: self.cfg["retrieval"]["k"]])
            msgs = [{"role": "system", "content": self.cfg["prompt"]["variants"][self.cfg["prompt"]["variant"]]},
                    {"role": "user", "content": f"Study materials:\n{ctx}\n\nQuestion: {question}"}]
            item = {"qid": f"hub{time.time_ns()}", "type": "open", "gold_ids": [], "reference_answer": "A grounded answer."}
            text, _, tout, _, _ = self.gen.chat(msgs, item, ids)
            refused = False
        secs = time.perf_counter() - t0
        with self.lock:
            self.db.execute("insert into log values (?,?,?,?,?,?,?,?)", (time.time(), self.phase, self.system, self.model,
                                                                    secs, tout, int(refused), json.dumps(ids)))
            self.db.commit()
        return {"answer": text, "cited_ids": ids, "refused": refused, "seconds": round(secs, 3)}


def make_handler(hub):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="application/json"):
            data = body.encode() if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            opts = "".join(f"<option>{s}</option>" for s in hub.strands)
            self._send(200, PAGE.format(opts=opts), "text/html")

        def do_POST(self):
            if self.path != "/ask":
                return self._send(404, json.dumps({"error": "use /ask"}))
            try:
                req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                self._send(200, json.dumps(hub.answer(req["question"], req.get("strand"))))
            except Exception as e:
                self._send(500, json.dumps({"error": str(e)}))
    return H


def serve(system="MAIN", port=8000, host="0.0.0.0", db=None, phase="alpha"):
    hub = Hub(system, db or ROOT / "hub" / "hub_log.sqlite", phase)
    srv = ThreadingHTTPServer((host, port), make_handler(hub))
    return srv


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", default="MAIN")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--phase", choices=["alpha", "beta", "measure"], default="alpha",
                    help="alpha and beta rows are testing data. Use measure only on the frozen version after Gate G4")
    a = ap.parse_args()
    s = serve(a.system, a.port, phase=a.phase)
    print(f"Hub running: open http://<this-device-ip>:{a.port} on a phone joined to the router. Ctrl+C to stop.")
    s.serve_forever()
