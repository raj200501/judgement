"""Exp 5 analysis (pre-registered in PREREG.md). Branch-point natural experiments on Qwen3-Coder/OpenHands, with the
same class-grouped node definition applied to the Llama SWE-agent data for a like-for-like comparison.
Usage: analyze.py            (writes results/summary.md, results/*.csv)"""
import os, sys, re
from collections import defaultdict
import numpy as np, pandas as pd
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from hindsight_audit.natural_experiments import joint_effects, heldout_calibration
MIN_RUNS, MAXDEPTH, B = 3, 12, 10000
rng = np.random.default_rng(20261212)

def find_nodes(ctx_ids, inst_ids, seqs, classes, ys, extra=None):
    """Prefix tree over history keys; at each depth d, branch on the class of step d. A decision node has >= 2 class
    branches with >= MIN_RUNS runs. Returns node table and long rows (node, group, depth, cls, y, run)."""
    by = defaultdict(list)
    for i, c in enumerate(ctx_ids): by[c].append(i)
    nodes, rows = [], []
    for ctx, idx0 in by.items():
        if len(idx0) < 2 * MIN_RUNS: continue
        frontier = {(): idx0}
        for d in range(MAXDEPTH):
            new = {}
            for pref, idx in frontier.items():
                at = [i for i in idx if len(seqs[i]) > d and len(classes[i]) > d]
                byc = defaultdict(list)
                for i in at: byc[classes[i][d]].append(i)
                big = sorted([(len(v), c, v) for c, v in byc.items() if len(v) >= MIN_RUNS], key=lambda t: (-t[0], t[1]))
                if len(big) >= 2:
                    nid = len(nodes)
                    (nA, cA, vA), (nB, cB, vB) = big[0], big[1]
                    nodes.append(dict(node=nid, ctx=ctx, instance_id=inst_ids[idx[0]], depth=d, node_n=len(at),
                                      class_A=cA, n_A=nA, s_A=float(sum(ys[i] for i in vA)),
                                      class_B=cB, n_B=nB, s_B=float(sum(ys[i] for i in vB)),
                                      branches={c: v for _, c, v in big}))
                    for i in at:
                        rows.append(dict(node=nid, group=inst_ids[i], depth=d, cls=classes[i][d], y=float(ys[i]), run=i))
                ch = defaultdict(list)
                for i in at: ch[seqs[i][d]].append(i)
                for k, v in ch.items():
                    if len(v) >= 2 * MIN_RUNS: new[pref + (k,)] = v
            frontier = new
            if not frontier: break
    return pd.DataFrame(nodes), pd.DataFrame(rows)

def contrast(N, X, Y, mode="top2"):
    """Per-node diffs rate(X) - rate(Y). top2: nodes whose two largest branches are {X, Y} (pre-registered);
    any: nodes where both X and Y have >= MIN_RUNS runs."""
    out = []
    for r in N.itertuples():
        if mode == "top2":
            if {r.class_A, r.class_B} != {X, Y}: continue
        elif not (X in r.branches and Y in r.branches): continue
        bx, by_ = r.branches[X], r.branches[Y]
        out.append(dict(instance_id=r.instance_id, depth=r.depth, nx=len(bx), ny=len(by_), bx=bx, by=by_))
    return pd.DataFrame(out)

def est(C, ys, B=B):
    if len(C) == 0: return dict(n=0, est=np.nan, lo=np.nan, hi=np.nan, p_one_sided_neg=np.nan)
    d = np.array([np.mean([ys[i] for i in a]) - np.mean([ys[i] for i in b]) for a, b in zip(C.bx, C.by)])
    w = 1.0 / (1.0 / C.nx.values + 1.0 / C.ny.values)
    m = float(np.sum(w * d) / np.sum(w))
    g = C.instance_id.values; ug = np.unique(g); gi = {u: np.where(g == u)[0] for u in ug}
    bs = np.empty(B)
    for b in range(B):
        take = np.concatenate([gi[u] for u in rng.choice(ug, len(ug))])
        bs[b] = np.sum(w[take] * d[take]) / np.sum(w[take])
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return dict(n=len(C), tasks=len(ug), est=m, lo=float(lo), hi=float(hi), p_one_sided_neg=float(np.mean(bs >= 0)))

def fmt(e): return "n=0" if e["n"] == 0 else f"{100 * e['est']:+.1f}pp [{100 * e['lo']:+.1f}, {100 * e['hi']:+.1f}] (nodes {e['n']}, tasks {e['tasks']})"

def load_openhands():
    S = pd.read_parquet(f"{DATA_ROOT}/openhands/steps.parquet")
    S["iterlimit"] = S.exit_status.str.contains("maximum iteration", case=False).astype(float)
    return S

def aclass(cmd):
    """Llama SWE-agent action classes, copied verbatim from experiments/decisions/find_decision_nodes.py."""
    c = cmd.strip()
    if not c: return "none"
    nm = c.split()[0]
    if nm == "create": return "create_repro" if re.search(r"repro|bug|issue|test", c, re.I) else "create_other"
    if nm in ("python", "python3"): return "run_tests" if re.search(r"test", c) else "run_python"
    if nm in ("pytest", "tox"): return "run_tests"
    if nm in ("search_dir", "search_file", "find_file", "grep", "find"): return "search"
    if nm in ("open", "goto", "scroll_down", "scroll_up"): return "navigate"
    if nm in ("ls", "cd", "pwd", "cat", "head", "tail"): return "shell_inspect"
    if nm == "edit": return "edit"
    if nm == "submit": return "submit"
    return "other"

def load_llama():
    df = pd.read_parquet(f"{DATA_ROOT}/derived/nebius_cmdseq.parquet")
    df = df[df.model_name == "swe-agent-llama-70b"].reset_index(drop=True)
    df["ctx"] = df.instance_id + "|" + df.issue_h + "|" + df.sys_h + "|" + df.model_name
    df["classes"] = [[aclass(c) for c in cs] for cs in df.cmds]
    df["ao"] = [[c + "\x1f" + str(o) for c, o in zip(cs, os_)] for cs, os_ in zip(df.cmds, df.obsh)]
    df["resolved"] = df.target.astype(float)
    return df

def run(label, df, key, out):
    ys = df.resolved.values.astype(float)
    N, R = find_nodes(df.ctx.values, df.instance_id.values, list(df[key]), list(df.classes), ys)
    out.append(f"\n### {label}: history key = `{key}`\n")
    if len(N) == 0:
        out.append("No decision nodes."); return N, R, {}
    out.append(f"Decision nodes: {len(N)} over {N.instance_id.nunique()} tasks; by depth: {N.depth.value_counts().sort_index().to_dict()}")
    pairs = N.apply(lambda r: "|".join(sorted([r.class_A, r.class_B])), axis=1).value_counts()
    out.append("Top-2 class pairs: " + ", ".join(f"{k} {v}" for k, v in pairs.head(10).items()))
    res = {}
    for X, Y in [("create_repro", "search"), ("create_repro", "navigate"), ("create_repro", "shell_inspect"),
                 ("navigate", "search"), ("search", "shell_inspect"), ("navigate", "shell_inspect"),
                 ("think", "shell_inspect"), ("think", "navigate"), ("run_python", "search"), ("edit", "search")]:
        for mode in ("top2", "any"):
            e = est(contrast(N, X, Y, mode), ys); res[(X, Y, mode)] = e
            if e["n"] >= 1: out.append(f"- {X} - {Y} [{mode}]: {fmt(e)}")
    return N, R, res

def main():
    out = ["# Exp 5: branch-point natural experiments, Qwen3-Coder/OpenHands vs Llama-3.1-70B/SWE-agent\n",
           "Effects are resolve-rate differences between sibling branches at nodes with identical history, weighted by "
           "1/(1/n_X+1/n_Y), 95% CIs from a task-cluster bootstrap (10,000 draws). One-sided p for R1 = bootstrap share >= 0."]
    S = load_openhands()
    out.append(f"\nOpenHands runs: {len(S)}, tasks {S.instance_id.nunique()}, contexts {S.ctx.nunique()}, resolve rate {S.resolved.mean():.3f}, "
               f"iteration-limit exits {S.iterlimit.mean():.3f}")
    allres = {}
    for key in ("exact", "ao"):
        N, R, res = run("OpenHands (Qwen3-Coder-480B)", S, key, out); allres[("oh", key)] = (N, R, res)
    L = load_llama()
    N, R, res = run("Llama-3.1-70B SWE-agent (same class-grouped method)", L, "ao", out); allres[("ll", "ao")] = (N, R, res)

    # R1 verdict
    e_ex = allres[("oh", "exact")][2].get(("create_repro", "search", "top2"), dict(n=0))
    e_ao = allres[("oh", "ao")][2].get(("create_repro", "search", "top2"), dict(n=0))
    out.append("\n## R1 (primary): create_repro - search < 0 on OpenHands")
    prim = e_ex if e_ex.get("n", 0) >= 30 else e_ao
    which = "exact-history nodes" if e_ex.get("n", 0) >= 30 else "action+observation nodes (exact-history n < 30 -> underpowered; secondary definition reported, as pre-registered)"
    out.append(f"Using {which}: {fmt(prim)}; one-sided p = {prim.get('p_one_sided_neg', np.nan):.4f}")

    # R3 mechanism on OpenHands at create_repro|search nodes
    for key in ("exact", "ao"):
        N = allres[("oh", key)][0]
        if len(N) == 0: continue
        C = contrast(N, "create_repro", "search", "top2")
        if len(C) == 0: continue
        for var in ("iterlimit", "n_steps"):
            v = S[var].values.astype(float)
            e = est(C, v, B=2000)
            out.append(f"- R3 [{key}] effect of create_repro (vs search) on {var}: {e['est']:+.3f} [{e['lo']:+.3f}, {e['hi']:+.3f}] (nodes {e['n']})")

    # R4 held-out calibration (joint node-FE), R5 naive dashboard vs NE
    out.append("\n## R4 held-out calibration and R5 naive dashboard ranking")
    for tag, df in (("oh", S), ("ll", L)):
        for key in (("exact", "ao") if tag == "oh" else ("ao",)):
            N, R, _ = allres[(tag, key)]
            if len(R) == 0: continue
            cal = heldout_calibration(R[["node", "group", "depth", "cls", "y"]], n_folds=5, seed=0)
            je = joint_effects(R)
            ref = "search" if "search" in je else max(je, key=lambda c: (R.cls == c).sum())
            ne = {c: je[c] - je[ref] for c in je}
            # naive within-task 'ever' association per class
            ys = df.resolved.values.astype(float); naive = {}
            for c in ne:
                has = np.array([c in set(cl) for cl in df.classes], float)
                g = df.instance_id.values
                yd = ys - pd.Series(ys).groupby(g).transform("mean").values
                hd = has - pd.Series(has).groupby(g).transform("mean").values
                naive[c] = float((hd * yd).sum() / (hd ** 2).sum()) if (hd ** 2).sum() > 0 else np.nan
            cls = [c for c in ne if c != ref and (R.cls == c).sum() >= 100 and not np.isnan(naive.get(c, np.nan))]
            dropped = [c for c in ne if c != ref and c not in cls]
            from scipy.stats import spearmanr
            rho = spearmanr([ne[c] for c in cls], [naive[c] for c in cls]).correlation if len(cls) >= 3 else np.nan
            out.append(f"- {tag}/{key}: held-out slope {cal['slope']:.2f} (SE {cal['se']:.2f}, rows {cal['n']}); "
                       f"joint effects vs {ref}: " + ", ".join(f"{c} {100 * ne[c]:+.1f}pp (naive within-task 'ever' {100 * naive[c]:+.1f}pp)" for c in cls)
                       + f"; Spearman(NE, naive) = {rho:.2f}" + (f"; omitted (rare, or present in every run): {dropped}" if dropped else ""))
    # R2 sign agreement: every top-2 class pair with >= 30 nodes in both agents (ao keys)
    out.append("\n## R2 sign agreement (every top-2 class pair with >= 30 nodes in both agents; ao history keys)")
    No, Nl = allres[("oh", "ao")][0], allres[("ll", "ao")][0]
    ys_o, ys_l = S.resolved.values.astype(float), L.resolved.values.astype(float)
    pk = lambda N: N.apply(lambda r: tuple(sorted([r.class_A, r.class_B])), axis=1)
    co, cl_ = pk(No).value_counts(), pk(Nl).value_counts()
    agree, tot = 0, 0
    for pair in sorted(set(co[co >= 30].index) & set(cl_[cl_ >= 30].index)):
        X, Y = pair
        eo, el = est(contrast(No, X, Y, "top2"), ys_o, B=2000), est(contrast(Nl, X, Y, "top2"), ys_l, B=2000)
        tot += 1; agree += int(np.sign(eo["est"]) == np.sign(el["est"]))
        out.append(f"- {X} - {Y}: Llama {fmt(el)} | OpenHands {fmt(eo)}")
    out.append(f"Same sign: {agree}/{tot}")
    # Exploratory: all OpenHands top-2 pairs with >= 30 nodes (ao)
    out.append("\n## Exploratory: all OpenHands top-2 class pairs with >= 30 nodes (ao)")
    for pair, n in co[co >= 30].items():
        e = est(contrast(No, pair[0], pair[1], "top2"), ys_o, B=2000)
        out.append(f"- {pair[0]} - {pair[1]}: {fmt(e)}")
    # Policy-mass check: share of runs taking each branch at create_repro|search nodes (Llama) and think|shell_inspect (OpenHands exact)
    for tag, N, X, Y in (("Llama ao", Nl, "create_repro", "search"), ("OpenHands exact", allres[("oh", "exact")][0], "think", "shell_inspect")):
        C = contrast(N, X, Y, "top2")
        if len(C): out.append(f"- {tag}: at {X}|{Y} nodes, share of sibling runs choosing {X} = {C.nx.sum() / (C.nx.sum() + C.ny.sum()):.2f}")
    open(os.path.join(RES, "summary.md"), "w").write("\n".join(out) + "\n")
    print("\n".join(out))

if __name__ == "__main__":
    main()
