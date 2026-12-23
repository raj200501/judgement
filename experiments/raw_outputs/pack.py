"""Pack the raw judge outputs and item keys of each judge experiment into <out dir>/<experiment>.jsonl.gz.

The inverse of restore.py. For each experiment it packs the top-level *.parquet files of <data root>/<experiment>/
(the item keys and run tables the build scripts wrote) and every file under its out/ folder (the raw judge outputs),
and nothing else: no rendered items, batch lists, instructions or batches.json.

One JSON line per file, sorted by path: {"path": <path relative to <data root>/<experiment>/>, "text": <contents>}
for UTF-8 text files and {"path": ..., "base64": <contents>} for parquet files (and any file that is not valid
UTF-8). Lines are pure ASCII. The gzip header has no file name and mtime 0, so packing the same files twice gives
the same bytes.

Usage:
  python -I experiments/raw_outputs/pack.py                  every experiment, from $JUDGEMENT_DATA (default
                                                             ~/judgement-data) into this folder
  python -I experiments/raw_outputs/pack.py frontier         only these experiments
  python -I experiments/raw_outputs/pack.py --data-root DIR --out-dir DIR2

Symbolic links, pickles and paths that restore.py would refuse stop the script before anything is written.
Standard library only.
"""
import argparse
import base64
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
EXPERIMENTS = ["dashboard", "debias", "decisions", "frontier", "hindsight", "implicit", "implicit7"]


def select(exp_dir):
    """Sorted paths, relative to exp_dir, of the files to pack."""
    if not os.path.isdir(exp_dir):
        sys.exit(f"{exp_dir}: no such folder")
    rel = [name for name in sorted(os.listdir(exp_dir))
           if name.endswith(".parquet") and os.path.isfile(os.path.join(exp_dir, name))]
    for dirpath, dirnames, filenames in os.walk(os.path.join(exp_dir, "out")):
        dirnames.sort()
        for f in sorted(filenames):
            rel.append(os.path.relpath(os.path.join(dirpath, f), exp_dir).replace(os.sep, "/"))
    for r in rel:
        p = os.path.join(exp_dir, r)
        if os.path.islink(p) or not os.path.isfile(p):
            sys.exit(f"not a regular file: {p}")
        if r.endswith((".pkl", ".pickle")):
            sys.exit(f"refusing to pack a pickle: {p}")
        if ".." in r or "\\" in r or r.startswith("/"):
            sys.exit(f"restore.py would refuse this path: {p}")
    return sorted(rel)


def record(exp_dir, rel):
    with open(os.path.join(exp_dir, rel), "rb") as fh:
        data = fh.read()
    if not rel.endswith(".parquet"):
        try:
            return {"path": rel, "text": data.decode("utf-8")}, len(data)
        except UnicodeDecodeError:
            pass
    return {"path": rel, "base64": base64.b64encode(data).decode("ascii")}, len(data)


def main():
    ap = argparse.ArgumentParser(description="Pack raw judge outputs and item keys into <experiment>.jsonl.gz files.")
    ap.add_argument("experiments", nargs="*", help=f"default: {' '.join(EXPERIMENTS)}")
    ap.add_argument("--data-root", default=DATA_ROOT,
                    help="default: $JUDGEMENT_DATA, or ~/judgement-data if it is not set")
    ap.add_argument("--out-dir", default=HERE, help="default: the folder of this script")
    args = ap.parse_args()

    plan = [(exp, select(os.path.join(args.data_root, exp))) for exp in (args.experiments or EXPERIMENTS)]
    os.makedirs(args.out_dir, exist_ok=True)
    for exp, rel in plan:
        exp_dir = os.path.join(args.data_root, exp)
        target = os.path.join(args.out_dir, f"{exp}.jsonl.gz")
        raw = 0
        try:
            with open(target + ".tmp", "wb") as fh:
                with gzip.GzipFile(filename="", mode="wb", fileobj=fh, compresslevel=9, mtime=0) as gz:
                    for r in rel:
                        rec, size = record(exp_dir, r)
                        gz.write((json.dumps(rec, ensure_ascii=True) + "\n").encode("ascii"))
                        raw += size
            os.replace(target + ".tmp", target)
        except BaseException:
            if os.path.exists(target + ".tmp"):
                os.unlink(target + ".tmp")
            raise
        kinds = {}
        for r in rel:
            k = r.split("/")[1] if r.startswith("out/") else "keys"
            kinds[k] = kinds.get(k, 0) + 1
        print(f"{exp}: {len(rel)} files, {raw:,} bytes -> {target} ({os.path.getsize(target):,} bytes); "
              + ", ".join(f"{k} {v}" for k, v in kinds.items()))


if __name__ == "__main__":
    main()
