"""A tiny synthetic sample, to try the file-based workflow without data of your own. Nothing in it is real.

    runs.jsonl          48 runs of 6 tasks (issues in a small date library) in the generic JSONL format
    swap_labels.csv     a toy judge's answers to the swap items of runs.jsonl (swap-items, default seed)
    events.csv          step-level behaviors of the runs (ran_tests, edited, wrote_repro), for landmark
    audit_my_judge.py   the same audit in Python: hindsight_audit.audit_judge around a judge function

`hindsight-audit examples DIR` copies these files to DIR; path(name) gives a file's location in the installed
package. make_sample.py regenerates them (python -m hindsight_audit.examples.make_sample).
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))

FILES = {
    "runs.jsonl": "48 synthetic runs of 6 tasks, in the generic JSONL format",
    "swap_labels.csv": "a toy judge's labels of the swap items of runs.jsonl (item_id + labels)",
    "events.csv": "step-level behaviors of the runs (run_id, step, behavior), for landmark",
    "audit_my_judge.py": "the same outcome-swap audit in Python, around a judge function",
}


def path(name):
    """The location of a bundled file, e.g. path("runs.jsonl")."""
    if name not in FILES:
        raise ValueError(f"no bundled file {name!r}; the files are {', '.join(FILES)}")
    return os.path.join(HERE, name)


def copy_to(dest):
    """Copy the bundled files to the folder dest (created if needed) and return their new paths. Nothing is copied if
    one of them already exists there (FileExistsError)."""
    os.makedirs(dest, exist_ok=True)
    targets = {name: os.path.join(dest, name) for name in FILES}
    for target in targets.values():
        if os.path.exists(target):
            raise FileExistsError(17, "file exists", target)
    for name, target in targets.items():
        shutil.copyfile(path(name), target)
    return list(targets.values())
