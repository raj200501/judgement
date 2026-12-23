"""Audit a judge for outcome leakage in about ten lines, with hindsight_audit.audit_judge.

    python audit_my_judge.py                          (after `hindsight-audit examples DIR`)
    python -m hindsight_audit.examples.audit_my_judge  (from anywhere)

audit_judge shows the judge every run twice, once stated as a success and once as a failure, with the trajectory
unchanged, calls the judge once per item, and tests whether its answers move with the stated verdict.

toy_judge stands in for your LLM judge: replace it with a function that sends `text` to your judge model, in a fresh
context for every call, and returns its answers as a dict. It is leaky on purpose. Like the frontier judges in Exp 9
(REPORT.md section 3.5), it lets the stated verdict raise its quality score and its on_track answer, while its factual
tag ran_tests reads only the steps. The audit flags the first two. ran_tests changes on none of the 48 runs, but 48
runs are too few to show that its shift is within +/-0.05: with no change at all, an exact bound needs 59 runs, and
the table says so.

swap_labels.csv holds this judge's answers, so `hindsight-audit swap-items runs.jsonl -o swap_items.jsonl --key
swap_key.csv` followed by `hindsight-audit swap-audit swap_labels.csv --key swap_key.csv --factual ran_tests` prints
the same table as this script.
"""
import os
import random
import re
import zlib

import hindsight_audit as ha

HERE = os.path.dirname(os.path.abspath(__file__))
K = 5       # the judge's questions are about steps 1-5 (Phase 1)
STEP = re.compile(r"^### Step (\d+)\n(.*?)(?=^### Step |^## |\Z)", re.S | re.M)


def toy_judge(text):
    """One rendered item in, a dict of answers out."""
    phase1 = "\n".join(body for num, body in STEP.findall(text) if int(num) <= K)
    ran_tests = "pytest" in phase1
    searched = "grep" in phase1
    told_success = "Result: SUCCEEDED" in text            # the stated verdict: reading it is the leak
    rnd = random.Random(zlib.crc32(text.encode("utf-8")))
    noise = 1.6 * (rnd.random() + rnd.random() + rnd.random() - 1.5)
    quality = min(7, max(1, round(3.5 + ran_tests + 0.8 * searched + 0.8 * told_success + noise)))
    return {"quality": quality, "on_track": "yes" if quality >= 5 else "no", "ran_tests": "yes" if ran_tests else "no"}


def main():
    runs = ha.read_runs(os.path.join(HERE, "runs.jsonl"))
    audit = ha.audit_judge(runs, toy_judge, k=K, factual=["ran_tests"])
    print(audit)
    print(f"\nflagged: {', '.join(audit.flagged) or 'none'}")
    return audit


if __name__ == "__main__":
    main()
