"""Delete generated outputs so a run starts fresh. Use it to remove demo outputs before the real study.

Command:  python 04_src/clean_outputs.py            # lists what would be deleted
          python 04_src/clean_outputs.py --yes      # deletes it
It only touches generated folders. It never touches 00_admin, 02_data/raw or the settings file.
With --keep-human it also leaves 02_data/human alone (use this once real ratings exist).
"""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ["02_data/synthetic", "02_data/processed", "02_data/human", "05_experiments/logs", "05_experiments/cache",
           "06_results/tables", "06_results/figures"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--keep-human", action="store_true")
    a = ap.parse_args()
    targets = []
    for rel in FOLDERS:
        if a.keep_human and rel == "02_data/human":
            continue
        folder = ROOT / rel
        targets += [f for f in folder.rglob("*") if f.is_file() and f.name != ".keep"]
    for f in targets:
        print(("deleting " if a.yes else "would delete ") + str(f.relative_to(ROOT)))
        if a.yes:
            f.unlink()
    if a.yes:
        for rel in FOLDERS:
            for d in sorted((ROOT / rel).rglob("*"), reverse=True):
                if d.is_dir() and not any(d.iterdir()):
                    d.rmdir()
    print(f"[done] {len(targets)} files {'deleted' if a.yes else 'listed. Add --yes to delete them'}")


if __name__ == "__main__":
    main()
