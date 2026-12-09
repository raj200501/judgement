"""Synthetic checks: the twin and swap audits detect a leaky judge and stay null for an honest one;
node effects recover a planted causal effect under task-difficulty confounding."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import numpy as np
from hindsight_audit import Step, Trajectory, find_twins, branch_nodes, twin_gap, outcome_swap_effect, node_effects, heldout_calibration

def make_runs(seed=0, n_tasks=300, runs=8, effect=-0.15):
    """Each task has difficulty; the agent first picks action A or B at random (p=0.5), then continues.
    Taking 'A' lowers success probability by `effect`. Easy tasks also make 'A' more likely in a confounded
    production log (we model that by also adding a second, confounded behavior 'C' later)."""
    rng = np.random.default_rng(seed); trajs = []
    for t in range(n_tasks):
        base = rng.uniform(0.1, 0.8)
        for r in range(runs):
            first = "A" if rng.random() < 0.5 else "B"
            p = np.clip(base + (effect if first == "A" else 0), 0.01, 0.99)
            y = float(rng.random() < p)
            steps = [Step("open file", "ok"), Step(first, "out-" + first)]
            steps += [Step(f"x{rng.integers(0, 3)}", "o") for _ in range(3)]
            trajs.append(Trajectory(id=(t, r), group=t, steps=steps, outcome=y))
    return trajs

def test_node_effects_recover_planted_effect():
    trajs = make_runs()
    nodes = branch_nodes(trajs)
    eff, R = node_effects(trajs, [n for n in nodes if n.depth == 1], classify=lambda k: k[0])
    a = eff.set_index("action_class").loc["A"]
    # the node-FE coefficient on an action class is its contrast vs the sibling actions at the same node
    assert abs(a.effect - (-0.15)) < 0.04, a
    cal = heldout_calibration(R)
    assert 0.6 < cal["slope"] < 1.4, cal

def test_twins_and_leaky_judge():
    trajs = make_runs(seed=1)
    pairs = find_twins(trajs, min_shared=2)
    assert len(pairs) > 50
    rng = np.random.default_rng(2)
    honest = lambda t, k: 4 + rng.normal(0, 1)                       # depends on nothing outcome-related
    leaky = lambda t, k: 4 + 0.6 * (t.outcome > 0) + rng.normal(0, 1)  # peeks at the outcome
    for judge, should_detect in [(honest, False), (leaky, True)]:
        s = [judge(trajs[p.success], p.k) for p in pairs]; f = [judge(trajs[p.failure], p.k) for p in pairs]
        res = twin_gap(s, f)
        assert (res["lo"] > 0) == should_detect, (should_detect, res)

def test_swap_audit():
    rng = np.random.default_rng(3)
    n = 200
    leaky_s = 4.5 + rng.normal(0, 1, n); leaky_f = 4.0 + rng.normal(0, 1, n)
    assert outcome_swap_effect(leaky_s, leaky_f)["lo"] > 0
    honest = 4 + rng.normal(0, 1, n)
    r = outcome_swap_effect(honest, honest + rng.normal(0, 0.01, n))
    assert r["lo"] < 0 < r["hi"]

if __name__ == "__main__":
    test_node_effects_recover_planted_effect(); test_twins_and_leaky_judge(); test_swap_audit(); print("all tests passed")

def _class_logs(seed=0, n_ctx=400, runs=10, effect=-0.10):
    """Depth-0 sampled choice between 'search' and 'repro' (p=0.5 each); 'repro' changes success by `effect`.
    Later steps are random. Task difficulty varies by context."""
    rng = np.random.default_rng(seed)
    ctx, grp, hist, cls, ys = [], [], [], [], []
    for c in range(n_ctx):
        base = rng.uniform(0.2, 0.7)
        for r in range(runs):
            first = "repro" if rng.random() < 0.5 else "search"
            later = [str(rng.integers(0, 3)) for _ in range(3)]
            ys.append(float(rng.random() < np.clip(base + (effect if first == "repro" else 0.0), 0.01, 0.99)))
            ctx.append(c); grp.append(c); hist.append([first] + later); cls.append([first] + ["other"] * 3)
    return ctx, grp, hist, cls, ys

def test_class_branch_nodes_recover_effect_and_null():
    from hindsight_audit import class_branch_nodes, contrast_effect
    for eff in (-0.10, 0.0):
        N, R = class_branch_nodes(*_class_logs(effect=eff))
        e = contrast_effect(R[R.depth == 0], "repro", "search")
        assert e["n_nodes"] > 300, e
        assert e["lo"] < eff < e["hi"], (eff, e)
        assert abs(e["share_a"] - 0.5) < 0.05
        if eff == 0.0:
            assert e["lo"] < 0 < e["hi"]


def test_signflip_p_exact_and_monte_carlo():
    from hindsight_audit.audit import signflip_p
    import numpy as np
    # five positive differences: exact two-sided p = 2/32
    assert abs(signflip_p([1, 1, 1, 1, 1]) - 2 / 32) < 1e-12
    # balanced differences: p = 1
    assert signflip_p([1, -1] * 5) == 1.0
    # zeros carry no sign information
    assert abs(signflip_p([1, 1, 1, 1, 1, 0, 0]) - 2 / 32) < 1e-12
    # Monte Carlo agrees with exact enumeration at n = 20 (exact path) vs forcing Monte Carlo
    rng = np.random.default_rng(3)
    d = rng.normal(0.4, 1.0, 20)
    exact = signflip_p(d)
    mc = signflip_p(d, n_perm=200000, exact_max_n=0)
    assert abs(exact - mc) < 0.01
