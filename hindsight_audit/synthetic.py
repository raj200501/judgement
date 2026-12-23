"""Synthetic agent runs with planted effects, for the demo and the tests. Nothing here is real data."""
import numpy as np

from .trajectory import Step, Trajectory

BRANCH_ACTIONS = ("write_repro_script", "search_code")
LATER_ACTIONS = ("open_file", "edit_file", "run_tests")


def simulate_runs(n_tasks=300, runs_per_task=8, branch_effect=-0.15, success_len=10, failure_len=20, min_len=4,
                  seed=0):
    """A world with one planted causal effect and a length-outcome link.

    Each task has a base success rate drawn from U(0.3, 0.8). Step 1 reads the issue (identical for every run of a
    task). At step 2 the agent picks write_repro_script or search_code with probability 1/2 each, and
    write_repro_script changes the success probability by `branch_effect`. Later steps are drawn uniformly from
    open_file, edit_file and run_tests and have no effect. Run length depends on the outcome: a run has min_len - 1
    steps plus a geometric number with mean success_len (successes) or failure_len (failures), as when failing agents
    keep going until they hit a limit. So any label that can fire at any step is more common in failed runs, although
    it causes nothing. Steps with the same action have the same observation, so runs of a task share prefixes (twins).
    """
    rng = np.random.default_rng(seed)
    runs = []
    for j in range(n_tasks):
        base = rng.uniform(0.3, 0.8)
        for r in range(runs_per_task):
            first = BRANCH_ACTIONS[0] if rng.random() < 0.5 else BRANCH_ACTIONS[1]
            p = base + (branch_effect if first == BRANCH_ACTIONS[0] else 0.0)
            y = float(rng.random() < min(max(p, 0.0), 1.0))
            n = min_len - 1 + int(rng.geometric(1.0 / (success_len if y else failure_len)))
            steps = [Step("read_issue", f"text of issue {j}"), Step(first, f"output of {first}")]
            steps += [Step(str(a), f"output of {a}") for a in rng.choice(LATER_ACTIONS, size=n - 2)]
            runs.append(Trajectory(id=f"task{j}-run{r}", group=f"task{j}", steps=steps, outcome=y,
                                   meta={"task_id": f"task{j}"}))
    return runs


def judge_labels(runs, k, leak=0.0, seed=0, noise=1.0, stated=None):
    """A simulated judge's score of steps 1..k of each run: 4 + 0.5 if search_code appears in steps 1..k, plus
    `leak` times the outcome the judge knows, plus N(0, noise) noise. The known outcome is the run's own outcome, or
    `stated` (one value or one per run) when the judge is told an outcome, as in an outcome-swap audit.
    k: one int for all runs or one per run."""
    rng = np.random.default_rng(seed)
    ks = np.broadcast_to(np.asarray(k), (len(runs),))
    told = None if stated is None else np.broadcast_to(np.asarray(stated, float), (len(runs),))
    out = np.empty(len(runs))
    for i, (t, kk) in enumerate(zip(runs, ks)):
        good = any(s.action == BRANCH_ACTIONS[1] for s in t.steps[:int(kk)])
        y = float(t.outcome) if told is None else float(told[i])
        out[i] = 4.0 + 0.5 * good + leak * y + rng.normal(0.0, noise)
    return out
