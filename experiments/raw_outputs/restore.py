"""Restore the raw judge outputs and item keys packed in this folder.

Each <experiment>.jsonl.gz holds one JSON object per line, one line per file:
  {"path": "<path relative to <data root>/<experiment>/>", "text": "<contents>"}    JSON files
  {"path": "...", "base64": "<contents>"}                                          parquet files
This script writes the files back byte for byte.

Usage (the data root is $JUDGEMENT_DATA, or ~/judgement-data if it is not set):
  python experiments/raw_outputs/restore.py                       all archives into <data root>/<experiment>/
  python experiments/raw_outputs/restore.py --data-root DIR       into DIR/<experiment>/ instead
  python experiments/raw_outputs/restore.py frontier hindsight    only these archives
  python experiments/raw_outputs/restore.py --check               compare with the files on disk, write nothing

A file that already exists with the same bytes is left alone. A file that exists with different bytes is reported
and left alone unless --force is given. An archive with a path that is absolute or contains ".." is refused as a
whole. The exit status is 1 if anything was refused, left different, not written or (with --check) missing.
Standard library only.
"""
import argparse
import base64
import gzip
import json
import os
import re
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
SUFFIX = ".jsonl.gz"


def find_archive(name):
    """An archive given by path, or by name (frontier or frontier.jsonl.gz) in this folder."""
    if name.endswith(SUFFIX) and os.path.isfile(name):
        return name
    return os.path.join(HERE, name if name.endswith(SUFFIX) else name + SUFFIX)


def bad_path(p):
    """Why the archive path p is unsafe, or None if it is a plain relative path."""
    if not isinstance(p, str) or not p:
        return "empty or not a string"
    if ".." in p:
        return 'contains ".."'
    if p.startswith(("/", "\\")) or os.path.isabs(p) or re.match(r"^[A-Za-z]:", p):
        return "absolute"
    if "\\" in p or "\x00" in p or "" in p.split("/") or "." in p.split("/"):
        return "not a normalized relative path"
    return None


def read_archive(path):
    """List of (relative path, bytes). Raises ValueError if any record is malformed or unsafe."""
    files, seen = [], set()
    with gzip.open(path, "rb") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except ValueError as e:
                raise ValueError(f"line {n}: not valid JSON: {e}") from None
            if not isinstance(rec, dict) or ("text" in rec) == ("base64" in rec) or \
                    not isinstance(rec.get("text", rec.get("base64")), str):
                raise ValueError(f"line {n}: expected an object with 'path' and a string 'text' or 'base64'")
            rel = rec.get("path")
            why = bad_path(rel)
            if why:
                raise ValueError(f"line {n}: refused path {rel!r} ({why})")
            if rel in seen:
                raise ValueError(f"line {n}: duplicate path {rel!r}")
            seen.add(rel)
            if "text" in rec:
                data = rec["text"].encode("utf-8")
            else:
                try:
                    data = base64.b64decode(rec["base64"], validate=True)
                except ValueError as e:
                    raise ValueError(f"line {n}: bad base64 for {rel!r}: {e}") from None
            files.append((rel, data))
    return files


def write_file(dest, data, mode):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(dest), prefix=".restore-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.chmod(tmp, mode)
        os.replace(tmp, dest)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def main():
    ap = argparse.ArgumentParser(description="Restore raw judge outputs and item keys under a data root.")
    ap.add_argument("experiments", nargs="*",
                    help="archive names (e.g. frontier) or paths; default: every archive here")
    ap.add_argument("--data-root", default=DATA_ROOT,
                    help="default: $JUDGEMENT_DATA, or ~/judgement-data if it is not set")
    ap.add_argument("--force", action="store_true", help="overwrite files whose contents differ")
    ap.add_argument("--check", action="store_true", help="only compare with the files on disk; write nothing")
    args = ap.parse_args()

    if args.experiments:
        archives = [find_archive(e) for e in args.experiments]
    else:
        archives = sorted(os.path.join(HERE, f) for f in os.listdir(HERE) if f.endswith(SUFFIX))
    if not archives:
        sys.exit(f"no {SUFFIX} archives found in {HERE}")
    root = os.path.abspath(args.data_root)
    umask = os.umask(0)
    os.umask(umask)
    mode = 0o666 & ~umask
    problems = 0

    for arc in archives:
        exp = os.path.basename(arc)[: -len(SUFFIX)]
        if not re.fullmatch(r"[A-Za-z0-9_-]+", exp) or not os.path.isfile(arc):
            print(f"{arc}: refused (no such archive, or not a plain experiment name)")
            problems += 1
            continue
        try:
            files = read_archive(arc)
        except (OSError, ValueError, EOFError, zlib.error) as e:
            print(f"{exp}: refused, nothing written: {e}")
            problems += 1
            continue
        counts = {"written": 0, "unchanged": 0, "overwritten": 0, "different": 0, "missing": 0, "failed": 0}
        for rel, data in files:
            dest = os.path.join(root, exp, *rel.split("/"))
            if os.path.lexists(dest) and not os.path.isfile(dest):
                print(f"  {exp}/{rel}: exists and is not a regular file; left alone")
                counts["different"] += 1
                continue
            old = None
            if os.path.isfile(dest):
                try:
                    with open(dest, "rb") as fh:
                        old = fh.read()
                except OSError as e:
                    counts["failed"] += 1
                    print(f"  {exp}/{rel}: could not read the existing file: {e}")
                    continue
            if old == data:
                counts["unchanged"] += 1
            elif args.check:
                counts["missing" if old is None else "different"] += 1
                print(f"  {exp}/{rel}: {'missing' if old is None else 'differs from the archive'}")
            elif old is not None and not args.force:
                counts["different"] += 1
                print(f"  {exp}/{rel}: differs from the archive; left alone (use --force to overwrite)")
            else:
                try:
                    write_file(dest, data, mode)
                except OSError as e:
                    counts["failed"] += 1
                    print(f"  {exp}/{rel}: could not write: {e}")
                    continue
                counts["written" if old is None else "overwritten"] += 1
        problems += counts["different"] + counts["missing"] + counts["failed"]
        print(f"{exp}: {len(files)} files -> {os.path.join(root, exp)}: "
              + ", ".join(f"{v} {k}" for k, v in counts.items() if v))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
