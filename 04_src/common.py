"""Shared helpers: settings, paths, seeds, JSONL logs, the demo watermark and text tools."""
import hashlib
import json
import os
import random
import re
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
WATERMARK = "SYNTHETIC DEMO DATA - not a result"
STOP = set("the a an of to in and or is are was were be by for on with as at from that this which what how why".split())


def load_config(path=None):
    path = Path(path) if path else ROOT / "03_configs" / "config.yaml"
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    return cfg


def p(cfg, key):
    """Absolute path for a key in cfg['paths']."""
    out = ROOT / cfg["paths"][key]
    out.parent.mkdir(parents=True, exist_ok=True)
    return out


def seed_all(seed):
    random.seed(seed)
    np.random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)


def read_jsonl(path):
    path = Path(path)
    if not path.exists():
        sys.exit(f"Missing file: {path}. Run the earlier step first (see README step table).")
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def is_demo(cfg):
    return cfg.get("mode", "demo") == "demo"


def tokens(text):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def stable_hash(*parts):
    return hashlib.sha256("||".join(str(x) for x in parts).encode()).hexdigest()


def ari(text):
    """Automated Readability Index (standard formula)."""
    words = re.findall(r"[A-Za-z0-9']+", text)
    sents = max(1, len(re.findall(r"[.!?]+", text)))
    if not words:
        return 0.0
    chars = sum(len(w) for w in words)
    return 4.71 * chars / len(words) + 0.5 * len(words) / sents - 21.43


def done(msg, nxt=None):
    print(f"[done] {msg}")
    if nxt:
        print(f"[next] {nxt}")


def raters_file(cfg):
    """Rater registry with consent boxes: 02_data/human/raters.csv, or the synthetic one in demo mode."""
    real = ROOT / cfg["paths"]["human"] / "raters.csv"
    if real.exists():
        return real
    if is_demo(cfg):
        return ROOT / cfg["paths"]["synthetic"] / "raters.csv"
    sys.exit(f"Missing {real}: one row per rater with consent1..consent5 and share6.")
