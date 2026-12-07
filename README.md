# offline-curriculum-hub

Curriculum-aware hybrid retrieval with quantised small language models on a Raspberry Pi 5 school hub,
for NaCCA Basic 9 Science. Rebuild of Rugemalila et al. (2026), *Technologies* 14(2), 129,
https://doi.org/10.3390/technologies14020129, plus a benchmark ladder, teacher ratings and on-device cost.

**Start with Appendix A: Testbed Guide.** It explains every step below for a first-time user.

## Quick start (demo: synthetic data, offline mock models, no keys, no cost)

```bash
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
bash run_demo.sh                                         # Windows without bash: run the steps in the table one by one
python -m pytest -q
```

Every demo table and figure says **SYNTHETIC DEMO DATA - not a result**. Delete demo outputs before the real run:
`python 04_src/clean_outputs.py --yes`, then set `mode: real` in `03_configs/config.yaml`.

## Run it on Kaggle

The demo has been run end to end on Kaggle (CPU, internet off): see [`offline-notebook.ipynb`](offline-notebook.ipynb).
The notebook reads the testbed from the Kaggle dataset `godfredboakyemensah/offline-curriculum-hub`, copies it to
`/kaggle/working`, runs `bash run_demo.sh` and `python -m pytest -q`, and shows the demo tables and figures.
GPU runs for the real models use Kaggle Notebooks within the weekly GPU quota.

## Step table

| Step | Script | Output | Feeds |
|---|---|---|---|
| 0 | `04_src/00_check_env.py` | environment report | setup |
| 1 | `04_src/01_get_data.py` (real) or `make_demo_data.py` (demo) | `02_data/raw/arc/` or `02_data/synthetic/` | data |
| 2 | `04_src/02_prepare.py` | passages and items in `02_data/processed/` | all |
| 3 | `04_src/03_split.py` | strand-grouped dev/test split (25/75) | all |
| 4 | `04_src/04_retrieve.py` | `05_experiments/logs/stream*_retrieval_*.jsonl` | Table S1, Figure 1 |
| 5 | `04_src/05_generate.py` (`--dry-run`, `--limit 10`, full) | `stream*_gen_*.jsonl` | Tables 2, 3 |
| 6 | `04_src/06_make_rating_sheets.py` (and `--tiebreak`) | blind sheets (form 07) | ratings |
| 7 | `04_src/07_rate_import.py` | `streamB_ratings.jsonl`, rater screening | Table 3, S2 |
| 8 | `04_src/08_device_bench.py` (`--real --url ... --meter ...`) | `device_*_p*.jsonl` | Table 4, Figure 2 |
| 9 | `04_src/09_ladder.py` | ladder, rated share, agreement, retrieval, MCQ tables | Tables 3, S1, S2 (RQ1) |
| 10 | `04_src/10_positive_control.py` | positive control | Table S3 |
| 11 | `04_src/11_transfer.py` | transfer and recovery | Table 6, Figure 3 (RQ2) |
| 12 | `04_src/12_cost.py` | latency, joules, battery hours, cedis | Table 4 (RQ1) |
| 13 | `04_src/13_integrity_report.py` | integrity report (supervisor) | rule 32 |
| 14 | `04_src/14_tables_from_logs.py` | `06_results/tables/TABLES.md`, figures | every table and figure |
| R | `release/make_release.py` | SHA-256 sums, release checklist | release |

Hub and device records: `hub/` holds the app, the health logger, the systemd services and `setup_pi.sh`. `08_device/` holds the
parts list, requirement-to-test table, build log, versions, defect log and field checks. Method: Appendix B, Part 2. Numbers: Appendix B, Part 1.

Owners: Godfred (steps 4, 5, 9, 10, scorer, stats, L4 reference), Nana Kwame (step 8, hub/), Hope (steps 1 to 3, retrieval metrics, transfer), Jonathan (steps 6, 7, 13, teacher panel).

## Rules

- One settings file (`03_configs/config.yaml`). No setting is hard-coded.
- One scorer (`04_src/scorer.py`) and per-item logs. Every table is made from the logs by code.
- The margin, test family and outcome table are frozen before any rating. The main system is never re-tuned after the ladder.
- Never commit private data: NaCCA text, teacher sheets, consent forms, keys (see `.gitignore`).
- Never send NaCCA text, teacher ratings or any participant data to an outside AI service.
- Never invent, copy or alter a rating, a time or an item. The integrity report makes it visible.
- Log every real use of an AI assistant in `07_docs/AI_USE_LOG.md`.

## Data licences

- ARC (Allen Institute for AI): fetched at run time, never redistributed. Licence CHECK (Hugging Face lists CC BY-SA 4.0).
- NaCCA curriculum text: used under written permission. Only passage IDs and hashes are shared.
- Teacher items: shared only with the item-release consent box.
- Own code: MIT (see LICENSE).

## Repository visibility

Public while you build and analyse. Private once results are final and writing starts. Public again with a Zenodo
release when the editor asks or at acceptance. Raw data, consent records and keys never go to GitHub at any stage.
