"""Check the machine before anything else: Python, packages, RAM, disk, GPU and keys (presence only, never values).

Command:  python 04_src/00_check_env.py
"""
import importlib
import os
import platform
import shutil
import sys

from common import done, load_config

CORE = ["numpy", "pandas", "yaml", "matplotlib", "pytest"]
EXTRA = ["sentence_transformers", "transformers", "torch", "pyarrow"]


def main():
    ok = True
    print(f"  Python {platform.python_version()} on {platform.system()} {platform.machine()}")
    if sys.version_info < (3, 10):
        print("  [fix] Python 3.10 or newer is needed. See Appendix A, A5.")
        ok = False
    for m in CORE:
        try:
            importlib.import_module(m)
            print(f"  [ok] {m}")
        except ImportError:
            print(f"  [fix] {m} missing: pip install -r requirements.txt")
            ok = False
    for m in EXTRA:
        try:
            importlib.import_module(m)
            print(f"  [ok] {m} (optional)")
        except ImportError:
            print(f"  [--] {m} not installed (only needed for real models: pip install -r requirements-extra.txt)")
    total, _, free = shutil.disk_usage(".")
    print(f"  disk free: {free/1e9:.1f} GB")
    try:
        import os as _o
        mem = _o.sysconf("SC_PAGE_SIZE") * _o.sysconf("SC_PHYS_PAGES") / 1e9
        print(f"  RAM: {mem:.1f} GB")
    except (ValueError, AttributeError, OSError):
        print("  RAM: not readable on this system")
    try:
        import torch
        print(f"  GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'none (CPU only)'}")
    except ImportError:
        print("  GPU: not checked (torch not installed)")
    cfg = load_config()
    env = cfg["models"]["server"]["api_key_env"]
    print(f"  key {env}: {'set' if os.environ.get(env) else 'not set (fine for demo and for llama-server without a key)'}")
    print(f"  mode: {cfg['mode']}")
    if not ok:
        sys.exit("Fix the items marked [fix], then run this check again.")
    done("environment ready", "bash run_demo.sh   (or follow the README step table)")


if __name__ == "__main__":
    main()
