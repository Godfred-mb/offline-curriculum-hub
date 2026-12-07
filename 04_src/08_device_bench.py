"""Device benchmark (RD6): latency and energy per answer at 1, 5 and 10 phones, on identical items.

Demo:  python 04_src/08_device_bench.py                       # simulated timings from config device.demo (no hardware)
Real:  python 04_src/08_device_bench.py --real --url http://<hub-ip>:8000 --system MAIN --meter meter_MAIN.csv
       Start hub/app.py on the Pi first. Phones are simulated by concurrent clients on a laptop joined to the hotspot.
       The meter CSV (time_s, voltage_v, current_a; CHECK your meter's export) gives energy per answer.
Output: 05_experiments/logs/device_{system}_p{phones}.jsonl  (qid, phones, run, latency_s, energy_j, ok)
"""
import argparse
import csv
import json
import threading
import time
import urllib.request

import numpy as np

from common import ROOT, done, is_demo, load_config, read_jsonl, write_jsonl

SPEED = {"qwen25_05b": 1.0, "main": 0.55, "modern": 0.35}   # demo only: relative generation speed


def demo_rows(cfg, system, phones, items):
    d = cfg["device"]["demo"]
    gen_key = cfg["systems"][system]["generator"]
    rng = np.random.default_rng(cfg["seed"] + 101 * phones + len(system))
    base = d["prompt_tokens"] / (d["prefill_tok_s"] * SPEED[gen_key]) + d["answer_tokens"] / (d["gen_tok_s"] * SPEED[gen_key])
    rows = []
    for it in items:
        for run in range(cfg["device"]["runs_per_item"]):
            lat = base * phones * rng.lognormal(0, 0.12)        # one CPU shared by all phones
            ok = rng.random() > 0.002 * phones
            rows.append({"qid": it["qid"], "phones": phones, "run": run, "latency_s": round(float(lat), 3),
                         "energy_j": round(float(base * rng.lognormal(0, 0.08) * d["power_w"]), 2), "ok": bool(ok), "temp_c": round(float(55 + 4 * phones + rng.normal(0, 2)), 1)})
    return rows


def post(url, payload, timeout=600):
    req = urllib.request.Request(url.rstrip("/") + "/ask", data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def real_rows(cfg, url, phones, items):
    for it in items[: cfg["device"]["warmup"]]:       # warm-up queries, discarded
        post(url, {"question": it["question"], "strand": it.get("strand")})
    rows, lock = [], threading.Lock()
    work = [(it, run) for run in range(cfg["device"]["runs_per_item"]) for it in items]

    def client(share):
        for it, run in share:
            t0 = time.time()
            try:
                post(url, {"question": it["question"], "strand": it.get("strand")})
                ok = True
            except Exception:
                ok = False
            with lock:
                rows.append({"qid": it["qid"], "phones": phones, "run": run, "t0": t0, "t1": time.time(),
                             "latency_s": round(time.time() - t0, 3), "energy_j": None, "ok": ok})
    threads = [threading.Thread(target=client, args=(work[i::phones],)) for i in range(phones)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    return rows


def add_energy(rows, meter_csv, cols):
    """Energy per answer = energy over the batch window / answers in the window (concurrent requests share power)."""
    data = list(csv.DictReader(open(meter_csv, encoding="utf-8")))
    t = np.array([float(r[cols["time"]]) for r in data])
    pw = np.array([float(r[cols["volts"]]) * float(r[cols["amps"]]) for r in data])
    start, end = min(r["t0"] for r in rows), max(r["t1"] for r in rows)
    if t.min() > start or t.max() < end:
        raise SystemExit("The meter log does not cover the whole run. Start the meter before the run and stop it after.")
    grid = np.linspace(start, end, 400)
    pw_grid = np.interp(grid, t, pw)                       # meters sample about once a second: interpolate
    trap = getattr(np, "trapezoid", None) or np.trapz
    energy = float(trap(pw_grid, grid))
    per = energy / max(1, sum(r["ok"] for r in rows))
    for r in rows:
        r["energy_j"] = round(per, 2)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--system", nargs="*", default=["L4_rebuilt", "MAIN", "L6_modern"])
    ap.add_argument("--phones", nargs="*", type=int)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--meter")
    a = ap.parse_args()
    cfg = load_config()
    items = [i for i in read_jsonl(ROOT / cfg["paths"]["processed"] / "streamB_items.jsonl") if i["split"] == "test" and i["type"] == "open"]
    items = items[: a.limit] if a.limit else items
    for system in a.system:
        for phones in a.phones or cfg["device"]["phones"]:
            if a.real:
                rows = real_rows(cfg, a.url, phones, items)
                if a.meter:
                    rows = add_energy(rows, a.meter, cfg["device"]["meter_csv_columns"])
            elif is_demo(cfg):
                rows = demo_rows(cfg, system, phones, items)
            else:
                raise SystemExit("Real mode needs --real and a running hub (see Appendix A, A9).")
            write_jsonl(ROOT / cfg["paths"]["logs"] / f"device_{system}_p{phones}.jsonl", rows)
            print(f"  {system:12s} phones={phones:2d}: {len(rows)} timed answers")
    done("device logs written", "python 04_src/09_ladder.py")


if __name__ == "__main__":
    main()
