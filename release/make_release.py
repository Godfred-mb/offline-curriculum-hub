"""Release check (RC9): SHA-256 of every file that goes into the tagged release, and a licence check list.

Command:  python release/make_release.py
Outputs:  release/SHA256SUMS.txt, release/RELEASE_CHECKLIST.md (fill the ticks by hand before tagging)
Private paths (00_admin, 02_data/raw, 02_data/human, caches) are never listed or released.
"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INCLUDE = ["03_configs", "04_src", "hub", "tests", "notebooks", "06_results", "05_experiments/logs", "01_audit", "07_docs",
           "README.md", "LICENSE", "requirements.txt", "requirements-extra.txt", "run_demo.sh"]
NEVER = ["00_admin", "02_data/raw", "02_data/human", "05_experiments/cache", ".env", "hub/hub_log.sqlite"]


def sha(p):
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def main():
    files = []
    for inc in INCLUDE:
        p = ROOT / inc
        files += [p] if p.is_file() else [f for f in sorted(p.rglob("*")) if f.is_file()]
    files = [f for f in files if not any(str(f.relative_to(ROOT)).startswith(n) for n in NEVER) and "__pycache__" not in str(f)]
    lines = [f"{sha(f)}  {f.relative_to(ROOT)}" for f in files]
    (ROOT / "release" / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n")
    demo = any("SYNTHETIC DEMO DATA" in f.read_text(errors="ignore") for f in files if f.suffix in (".md", ".json") and "06_results" in str(f))
    checklist = f"""# Release checklist (tick each before tagging)

- [ ] Results are real: no file in 06_results carries the demo watermark{"  <-- DEMO OUTPUTS FOUND: delete them first" if demo else ""}
- [ ] Tag created (for example v1.0-submission) and quoted in the manuscript
- [ ] Every table and figure in the paper maps to a script in the README step table
- [ ] Logs for every rung and device run are included (05_experiments/logs)
- [ ] SHA256SUMS.txt regenerated after the last change ({len(lines)} files listed)
- [ ] Licence check: own code MIT; ARC not included (fetched by script); NaCCA text not included (IDs and hashes only);
      model weights not included (names and SHA-256 in config.yaml); teacher items only with release consent
- [ ] No private data: 00_admin, 02_data/raw, 02_data/human, caches, keys and consent forms absent
- [ ] Zenodo archive DOI added at acceptance
"""
    (ROOT / "release" / "RELEASE_CHECKLIST.md").write_text(checklist)
    print(f"[done] {len(lines)} files checksummed in release/SHA256SUMS.txt. Demo outputs present: {demo}")
    if demo:
        print("[warn] Demo outputs must be deleted before a real release.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
