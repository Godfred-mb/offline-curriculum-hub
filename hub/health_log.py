"""Hub health logger: one CSV row per interval with temperature, throttle flags, load and memory.

Runs on the Raspberry Pi as a service (hub-health.service). Off the Pi it still runs and leaves
the Pi-only columns blank, so tests can check it anywhere. It never records anything about users.

    python hub/health_log.py --out 08_device/field/health_G15-HUB-01.csv --every 60
"""
import argparse
import csv
import os
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

COLS = ["time_utc", "device_id", "temp_c", "throttled_hex", "under_voltage_now", "throttled_now",
        "load1", "mem_used_mb", "disk_free_gb", "uptime_s"]


def _vcgencmd(arg):
    exe = shutil.which("vcgencmd")
    if not exe:
        return None
    try:
        return subprocess.run([exe, arg], capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def read_temp_c():
    p = Path("/sys/class/thermal/thermal_zone0/temp")
    try:
        return round(int(p.read_text().strip()) / 1000, 1)
    except (OSError, ValueError):
        return None


def read_throttled():
    """Return the get_throttled hex string and the two 'now' flags (bit 0 low voltage, bit 2 throttled)."""
    out = _vcgencmd("get_throttled")
    if not out or "=" not in out:
        return None, None, None
    hx = out.split("=", 1)[1]
    try:
        v = int(hx, 16)
    except ValueError:
        return hx, None, None
    return hx, int(bool(v & 0x1)), int(bool(v & 0x4))


def read_mem_used_mb():
    try:
        info = {}
        for line in Path("/proc/meminfo").read_text().splitlines():
            k, v = line.split(":", 1)
            info[k] = int(v.split()[0])
        return round((info["MemTotal"] - info["MemAvailable"]) / 1024)
    except (OSError, KeyError, ValueError):
        return None


def read_uptime_s():
    try:
        return int(float(Path("/proc/uptime").read_text().split()[0]))
    except (OSError, ValueError, IndexError):
        return None


def sample(device_id):
    hx, uv, th = read_throttled()
    try:
        load1 = round(os.getloadavg()[0], 2)
    except OSError:
        load1 = None
    return {"time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "device_id": device_id,
            "temp_c": read_temp_c(), "throttled_hex": hx, "under_voltage_now": uv, "throttled_now": th,
            "load1": load1, "mem_used_mb": read_mem_used_mb(),
            "disk_free_gb": round(shutil.disk_usage("/").free / 1e9, 1), "uptime_s": read_uptime_s()}


def append_row(path, row):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        if new:
            w.writeheader()
        w.writerow({k: ("" if row.get(k) is None else row[k]) for k in COLS})
        f.flush()
        os.fsync(f.fileno())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="08_device/field/health.csv")
    ap.add_argument("--device-id", default=os.uname().nodename)
    ap.add_argument("--every", type=float, default=60.0, help="seconds between rows")
    ap.add_argument("--count", type=int, default=0, help="rows to write, 0 means run until stopped")
    a = ap.parse_args()
    n = 0
    while True:
        append_row(a.out, sample(a.device_id))
        n += 1
        if a.count and n >= a.count:
            break
        time.sleep(a.every)


if __name__ == "__main__":
    main()
