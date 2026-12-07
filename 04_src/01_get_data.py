"""Get the data for this study.

Demo mode:  copies nothing from the internet. Run make_demo_data.py first.
Real mode:  fetches ARC questions from Hugging Face (parquet) and, optionally, the ARC corpus zip from AI2.
            Third-party data is fetched at run time and never committed (see .gitignore).

Commands:
  python 04_src/01_get_data.py                        # demo or real, by config mode
  python 04_src/01_get_data.py --arc-corpus           # real: also download the ARC corpus zip (about 0.7 GB, check your data bundle)
Outputs (real): 02_data/raw/arc/{ARC-Easy,ARC-Challenge}_{train,validation,test}.parquet, 02_data/raw/arc/SHA256SUMS.txt
"""
import argparse
import sys
import urllib.request

from common import ROOT, done, is_demo, load_config, sha256_file

HF = "https://huggingface.co/datasets/allenai/ai2_arc/resolve/main/{cfg}/{split}-00000-of-00001.parquet"
CORPUS = "https://ai2-public-datasets.s3.amazonaws.com/arc/ARC-V1-Feb2018.zip"   # CHECK the link on allenai.org/data/arc


def fetch(url, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"  downloading {url}")
    try:
        urllib.request.urlretrieve(url, dest)
    except Exception as e:  # network blocked, proxy or moved file
        sys.exit(f"Could not download {url}: {e}. Check your connection or the link, then run this step again.")
    print(f"  saved {dest} ({dest.stat().st_size/1e6:.1f} MB) sha256={sha256_file(dest)[:16]}...")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arc-corpus", action="store_true")
    a = ap.parse_args()
    cfg = load_config()
    if is_demo(cfg):
        if not (ROOT / cfg["paths"]["synthetic"] / "items.jsonl").exists():
            sys.exit("Demo data missing. Run: python 04_src/make_demo_data.py")
        done("demo mode: synthetic data already in 02_data/synthetic, nothing to download", "python 04_src/02_prepare.py")
        return
    out = ROOT / cfg["paths"]["raw"] / "arc"
    lines = []
    for c in cfg["data"]["arc_configs"]:
        for split in ["train", "validation", "test"]:
            dest = out / f"{c}_{split}.parquet"
            if not dest.exists():
                fetch(HF.format(cfg=c, split=split), dest)
            lines.append(f"{sha256_file(dest)}  {dest.name}")
    if a.arc_corpus:
        dest = out / "ARC-V1-Feb2018.zip"
        if not dest.exists():
            fetch(CORPUS, dest)
        lines.append(f"{sha256_file(dest)}  {dest.name}")
    (out / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n")
    print("  ARC split sizes to check: Challenge test 1,172 and Easy test 2,376 (allenai.org/data/arc).")
    done("ARC fetched and checksummed in 02_data/raw/arc", "python 04_src/02_prepare.py")


if __name__ == "__main__":
    main()
