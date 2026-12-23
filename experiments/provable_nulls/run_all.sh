#!/usr/bin/env bash
# Rerun the provable-nulls pipeline end to end (CPU only, about 5 minutes, 3 worker processes).
# Derived parquet files go to derived/provable_nulls under $JUDGEMENT_DATA (default ~/judgement-data, outside the
# repo); tables go to results/.
set -euo pipefail
PY="${PYTHON:-python} -I -W ignore"   # set PYTHON to the interpreter with the dependencies
HERE="$(cd "$(dirname "$0")" && pwd)"
DATA="${JUDGEMENT_DATA:-$HOME/judgement-data}"
OUT="$DATA/derived/provable_nulls"
mkdir -p "$OUT/pilot" "$HERE/results"
$PY "$HERE/extract_llama.py" "$OUT"
$PY "$HERE/extract_frontier.py" "$OUT"
# pilot reproduction: scripts copied verbatim from the session scratchpad; they read nc_features.parquet from the cwd
(cd "$OUT/pilot" && $PY "$HERE/pilot/extract_nc.py" nc_features.parquet \
  && for s in analyze_nc rank_nc rm_nc; do $PY "$HERE/pilot/$s.py" > "$HERE/results/pilot_$s.txt"; done)
$PY "$HERE/analyze.py"
$PY "$HERE/audit_regex.py"
$PY "$HERE/explore.py" > /dev/null
rm -rf "$HERE/__pycache__"
