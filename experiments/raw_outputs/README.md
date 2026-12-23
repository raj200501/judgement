# Raw judge outputs

The judges' outputs cannot be regenerated, so they are kept here together with the item keys the analyses join them
to. Once they are restored, the analyses of the judge experiments run from a fresh clone. That covers Exp 1-4 and
6-9e: their `analyze*.py`, `frontier/rationale_check.py` and `frontier/difficulty_shortcut.py`, plus
`export_labels.py`. With the restored files the analyses reproduce their committed result files byte for byte, and
`export_labels.py` reproduces every label table (the gzip headers of the files from before Exp 9 record the time
they were written, so those bytes differ). Two of the analyses also need files from the public data (see below).

## Restore and run

The analysis and build scripts read and write their data under `$JUDGEMENT_DATA`, which defaults to
`~/judgement-data`. Restore the archives there and rerun any analysis:

    python experiments/raw_outputs/restore.py
    python experiments/hindsight/analyze.py

To use another folder, set `JUDGEMENT_DATA` to its absolute path first (for example
`export JUDGEMENT_DATA=/data/judgement`).

`restore.py` writes every file to `$JUDGEMENT_DATA/<experiment>/`. Options:

- `--data-root DIR` writes to `DIR/<experiment>/` instead.
- Names such as `restore.py frontier` restore only those archives.
- `--check` compares the archives with the files on disk and writes nothing.
- `--force` overwrites files whose contents differ. Without it, they are reported and left alone.

It refuses any path that is absolute or contains `..`, and needs only the Python standard library. The analyses
write their tables to the `results/` folders in the repo. `frontier/analyze_single.py` also honors `FRONTIER_DATA`
and `FRONTIER_RES`, which override its data and results folders.

## What is in the archives

There is one gzip-compressed JSON Lines file per experiment, with one line per file, sorted by path:
`{"path": ..., "text": ...}` for JSON files and `{"path": ..., "base64": ...}` for parquet files. Paths are relative
to `$JUDGEMENT_DATA/<experiment>/`. Each `out/<judge>/` folder holds the raw outputs of one judge, one JSON array per
batch. Folder names are the ones the analysis scripts expect. The `.parquet` files are the item keys and run tables
that the build scripts wrote when the items were judged.

| Archive | Experiment | Files |
|---|---|---|
| `hindsight.jsonl.gz` | Exp 1, Exp 2 | `key.parquet`, `exp2_key.parquet`, `out/<judge>/` (2 judges, 96 files each), `out/exp2/` (10) |
| `decisions.jsonl.gz` | Exp 3 | `key.parquet`, `out/<judge>/` (2 × 25) |
| `dashboard.jsonl.gz` | Exp 4 | `key.parquet`, `out/<judge>/` (2 × 45) |
| `implicit.jsonl.gz` | Exp 6 | `key.parquet`, `out/<judge>/` (110 and 70) |
| `implicit7.jsonl.gz` | Exp 7 | `key.parquet`, `out/<judge>/` (70) |
| `debias.jsonl.gz` | Exp 8 | `key.parquet`, `out/<judge>/` (118) |
| `frontier.jsonl.gz` | Exp 9-9e | `key.parquet`, `runs.parquet`, `forecast_key.parquet`, `patch_key.parquet`, `rationale_key.parquet`, `single_key.parquet`; `out/<judge>/` (Exp 9, 2 × 183), `out/<judge>_solo/` (stateless check, 60), `out/<judge>_fc/` (9b, 2 × 92), `out/<judge>_patch/` (9c, 2 × 46), `out/rationale/` (9d, 12), `out/<judge>_single/` (9e, 2 × 456) |

The archives hold 2,349 files: 4.9 MB unpacked, 1.3 MB packed. They leave out the rendered items, batch lists and
judge instructions, because no analysis reads them. The items are rebuilt by the `build_*.py` scripts, and the
instructions are in `experiments/judge_instructions/`. The trajectories themselves are not included, but the archives carry
material derived from the public datasets: instance and run ids, run outcomes, exit statuses, tool-call counts and short
quoted commands in the item keys, and judge labels and rationales about the rendered trajectories.

## Inputs to rebuild from the public data

Download the datasets under `$JUDGEMENT_DATA` as described under "Reproducing" in the top-level README. The commands
below use the variable, so set it first (`export JUDGEMENT_DATA=$HOME/judgement-data` for the default folder), then:

| File under `$JUDGEMENT_DATA` | Needed by | Rebuild with |
|---|---|---|
| `derived/nebius_cmdseq.parquet` | `decisions/analyze_decisions.py`, `frontier/difficulty_shortcut.py` | `mkdir -p "$JUDGEMENT_DATA/derived" && python experiments/pilot/extract_cmdseq.py "$JUDGEMENT_DATA/nebius_swe_agent" "$JUDGEMENT_DATA/derived/nebius_cmdseq.parquet"` |
| `derived/decision_nodes.parquet` | `decisions/analyze_decisions.py` | `python experiments/decisions/find_decision_nodes.py` (after the command above) |
| `swe_rebench_lb/python_spring2026/*.parquet` | `frontier/difficulty_shortcut.py` | nothing to rebuild: these are the downloaded leaderboard shards |

The other judge-experiment analyses need only the restored files.

Two analyses use no judges and need no restored files:

- `provable_nulls/analyze.py` needs `derived/nebius_features.parquet`
  (`python experiments/pilot/extract_features.py "$JUDGEMENT_DATA/nebius_swe_agent" "$JUDGEMENT_DATA/derived/nebius_features.parquet"`)
  and `derived/provable_nulls/`. `bash experiments/provable_nulls/run_all.sh` writes the latter and runs the analysis.
- `replication_openhands/analyze.py` needs `openhands/steps.parquet` (`python experiments/replication_openhands/extract.py`)
  and `derived/nebius_cmdseq.parquet`.
- `bash experiments/immortal/run_all.sh` needs `derived/nebius_features.parquet`, `derived/nebius_cmdseq.parquet` and
  `derived/decision_nodes.parquet` (commands above), and builds the rest.

Only one script reads rendered items: the post hoc `implicit/posthoc_termination.py`, which reads
`implicit/items/*.md`. To rebuild them, run `experiments/implicit/build_items.py`. It needs:

- `derived/twin_pairs.parquet` and `derived/same_twins.parquet`, from `experiments/twins/find_twins.py` and
  `experiments/implicit/find_same_twins.py`;
- `hindsight/JUDGE_INSTRUCTIONS.md`, a copy of `experiments/judge_instructions/hindsight.md`.

`build_items.py` also rewrites `implicit/key.parquet`, so run `restore.py --force implicit` afterwards.

## Repack

After new judge outputs are written under `$JUDGEMENT_DATA`, rebuild the archives in this folder:

    python experiments/raw_outputs/pack.py              # every experiment
    python experiments/raw_outputs/pack.py frontier     # only this one

`pack.py` takes the top-level `*.parquet` files and everything under `out/` of each experiment, and nothing else.
`--data-root DIR` reads from `DIR/<experiment>/` and `--out-dir DIR` writes the archives elsewhere. The archives are
byte-stable: packing unchanged files gives identical bytes, so git shows only real changes. The current archives were
checked for e-mail addresses, access tokens, API keys and personal names before they were committed; check new outputs
the same way before committing a repack.
