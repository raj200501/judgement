#!/usr/bin/env bash
# Rerun the immortal-time experiment end to end. CPU only, single core, about 10 minutes, peak about 1.6 GB RAM.
# No network, no LLM calls. Each script prints its tables and writes them to results/.
# Data files are read and written under $JUDGEMENT_DATA (default ~/judgement-data).
set -euo pipefail
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=("${PYTHON:-python}" -I -W ignore)   # set PYTHON to the interpreter with the dependencies
"${PY[@]}" extract_steps.py        # per-step flags -> $JUDGEMENT_DATA/derived/immortal_steps.parquet (+ consistency check)
"${PY[@]}" sim_check.py            # unit check on simulated runs with known truth (run before real data)
"${PY[@]}" placebo_battery.py      # (a) noise and onset-permuted placebos
"${PY[@]}" injection_recovery.py   # (b) planted effects
"${PY[@]}" real_behaviors.py       # (c) ten real behaviors
"${PY[@]}" referee_nat.py          # (d) natural-experiment referee
"${PY[@]}" posthoc.py              # post hoc (not pre-registered): descriptives and attenuation factors
