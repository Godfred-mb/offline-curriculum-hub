#!/usr/bin/env bash
# Whole pipeline on synthetic data with offline mock models. No keys, no downloads, no cost.
# Every output carries the watermark "SYNTHETIC DEMO DATA - not a result". Delete demo outputs before the real run.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python}
step() { echo; echo "=== $1"; }
step "0 environment";            $PY 04_src/00_check_env.py
step "1 demo data";              $PY 04_src/make_demo_data.py
step "2 get data";               $PY 04_src/01_get_data.py
step "3 prepare";                $PY 04_src/02_prepare.py
step "4 split";                  $PY 04_src/03_split.py
step "5 retrieve";               $PY 04_src/04_retrieve.py
step "6 generate (dry run)";     $PY 04_src/05_generate.py --dry-run --stream B --systems MAIN | tail -n 3
step "7 generate";               $PY 04_src/05_generate.py
step "8 notes lookup (demo)";    $PY 04_src/demo_simulate_lookup.py
step "9 rating sheets";          $PY 04_src/06_make_rating_sheets.py
step "10 ratings (demo)";        $PY 04_src/demo_simulate_ratings.py
step "11 import ratings";        $PY 04_src/07_rate_import.py
step "11b third-rater round";    $PY 04_src/06_make_rating_sheets.py --tiebreak
step "11c third ratings (demo)"; $PY 04_src/demo_simulate_ratings.py --tiebreak
step "11d import again";         $PY 04_src/07_rate_import.py
step "12 device bench (demo)";   $PY 04_src/08_device_bench.py
step "13 ladder";                $PY 04_src/09_ladder.py
step "14 positive control";      $PY 04_src/10_positive_control.py
step "15 transfer";              $PY 04_src/11_transfer.py
step "16 cost";                  $PY 04_src/12_cost.py
step "17 integrity report";      $PY 04_src/13_integrity_report.py
step "18 tables and figures";    $PY 04_src/14_tables_from_logs.py
echo; echo "Demo finished. Open 06_results/tables/TABLES.md and 06_results/figures/. These are SYNTHETIC, not results."
