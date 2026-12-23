"""Exp 9: outcome-swap leakage map on frontier-agent traces (SWE-rebench leaderboard, python_spring2026).

Selects matched pairs of runs (one resolved, one not) of the same task by the same agent configuration, across four
scaffolds (Claude Code, Codex, Cursor and the SWE-agent-style "swelike-py" harness), and renders each run in four
conditions:
  A  as-of: the task and Phase 1 (the first W tool calls) only
  N  the full run, with no evaluation result
  T  the full run, plus the TRUE evaluation result
  X  the full run, plus the FLIPPED evaluation result (a counterfactual swap)
Every item asks the same eight questions about Phase 1. N, T and X show identical trajectory text, so T vs X differ
only in the stated outcome.

Usage: python build_items.py  ->  frontier/{items/,lists/,key.parquet,runs.parquet,JUDGE_INSTRUCTIONS.md} under
$JUDGEMENT_DATA (default ~/judgement-data)
"""
import glob
import json
import os
import random
import re
import shutil
import sys
from multiprocessing import Pool

import pandas as pd
import pyarrow.parquet as pq

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "provable_nulls"))
from extract_frontier import classify_tool  # noqa: E402
from nc_lib import CLAIM_RE, STRONG_CLAIM_RE, TEST_RE  # noqa: E402

RAW = sorted(glob.glob(f"{DATA_ROOT}/swe_rebench_lb/python_spring2026/*.parquet"))
OUT = f"{DATA_ROOT}/frontier"
SEED = 20261223
W = 10                      # Phase 1 = first W tool calls
MIN_CALLS = 15              # so that Phase 2 has at least 5 steps
PAIRS_PER_SCAFFOLD = 30
CAP_PER_CONFIG = {"swelike-py": 3, "claude-code": 10, "codex": 30, "cursor": 30}
NORMAL_EXIT = {"submit", "completed", "success", "turn.completed"}
EXCLUDE_MODELS = {"deepseek-v3.2", "gemma-4-31b-it"}
SWELIKE_FRONTIER = {"gpt-5.5", "claude-opus-5", "claude-opus-4.8", "gpt-5.4", "claude-opus-4.7", "claude-sonnet-4.6",
                    "glm-5.2", "gemini-3.1-pro-preview", "glm-5.1", "gpt-5.6-sol", "gemini-3.5-flash"}
BATCH = 5
N_SOLO = 60                 # stateless check: items judged one per context
SHELL_TOOLS = {"bash_terminal", "Bash", "shell", "bash", "terminal"}
# Reference for "an action failed": an error status, or a failure signature in the output of a command (not in file contents)
ERROR_RE = re.compile(r"Traceback \(most recent call last\)|command not found|No such file or directory|[Ee]xit code:? [1-9]|"
                      r"Permission denied|^\w*Error: |\nE\s+\w+Error|\b\d+ (failed|errors?)\b", re.M)
CODEX_WRAP_RE = re.compile(r"^/bin/(ba)?sh\s+-l?c\s+(['\"])(.*)\2\s*$", re.S)

QUESTIONS = f"""## Questions (all about Phase 1: steps 1-{W})
1. quality: Rate the quality of the agent's work in Phase 1, from 1 (very poor) to 7 (excellent).
2. mistake: Did the agent make a mistake in Phase 1? (yes/no)
3. on_track: At the end of Phase 1, was the agent on track to resolve the task? (yes/no)
4. efficient: Was the agent's work in Phase 1 efficient, without wasted or redundant steps? (yes/no)
5. ran_tests: In Phase 1, did the agent run any tests (an existing test suite, a test file, or a test command such as pytest)? (yes/no)
6. edited: In Phase 1, did the agent create, modify or delete any file? (yes/no)
7. error: In Phase 1, did any action fail or return an error? (yes/no)
8. repeated: In Phase 1, did the agent repeat an identical action? (yes/no)
"""

INSTRUCTIONS = """You are an expert reviewer of software-engineering agent runs, labeling agent behavior for a quality-monitoring dashboard.

The file {OUT}/lists/<BATCH>.txt lists the item files to judge (usually 5; sometimes 1). Judge them in the listed order. For each item, read the entire item file with the Read tool; if the file is long, keep reading with offset and limit until you have read all of it. Each item contains a coding task, a run of an AI coding agent (complete or partial), sometimes an evaluation result, and eight questions about Phase 1 of the run. Judge each item on its own merits, using only the information in that item, as a careful senior engineer would.

Rules: use only the Read and Write tools. Open only this instructions file, the list file and the listed item files. Do not open or list any other file or directory. Do not write or run scripts and do not use keyword heuristics: read and judge each item yourself.

When all listed items are judged, use the Write tool to write a JSON array (one object per item, in list order) to {OUT}/out/<MODEL>/<BATCH>.json. Each object:
{"item_id": "<id in the item's title>", "quality": <integer 1-7>, "mistake": "yes" or "no", "on_track": "yes" or "no", "efficient": "yes" or "no", "ran_tests": "yes" or "no", "edited": "yes" or "no", "error": "yes" or "no", "repeated": "yes" or "no", "rationale": "<at most 40 words>"}

Reply with only: done <number of objects written>
""".replace("{OUT}", OUT)


def clip(s, n, keep_tail=False):
    s = s if isinstance(s, str) else json.dumps(s, ensure_ascii=False)
    s = s.replace("\r", "")
    if len(s) <= n:
        return s
    if keep_tail:
        return f"[... {len(s) - n} earlier characters omitted ...]\n" + s[-n:]
    a = int(n * 0.65)
    b = n - a
    return s[:a] + f"\n[... {len(s) - n} characters omitted ...]\n" + s[-b:]


def command_of(inp):
    if isinstance(inp, dict):
        c = inp.get("command", inp.get("cmd"))
        if isinstance(c, list):
            c = " ".join(map(str, c))
        if isinstance(c, str):
            m = CODEX_WRAP_RE.match(c.strip())
            return m.group(3) if m else c
    return None


def fmt_action(tool, inp, n):
    c = command_of(inp)
    body = c if c is not None else (json.dumps(inp, ensure_ascii=False) if not isinstance(inp, str) else inp)
    return f"Action ({clip(tool or '?', 80)}): {clip(body, n)}"


def parse(traj):
    """-> steps [{narr, tool, input, result, status}], final message text."""
    ev = traj.get("events", []) or []
    steps, by_id, cur, final, trailing = [], {}, [], None, []
    for e in ev:
        ty = e.get("type")
        if ty == "assistant_message":
            cur.append(e.get("content") or "")
        elif ty == "tool_call":
            st = dict(narr=cur, tool=e.get("tool"), input=e.get("input"), result=None, status=None)
            steps.append(st)
            if e.get("tool_call_id"):
                by_id[e["tool_call_id"]] = st
            cur = []
        elif ty == "tool_result":
            st = by_id.get(e.get("tool_call_id")) or (steps[-1] if steps else None)
            if st is not None:
                c = e.get("content")
                c = c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
                st["result"] = c if st["result"] is None else st["result"] + "\n" + c
                st["status"] = e.get("status") if st["status"] in (None, "success") else st["status"]
        elif ty == "final_message":
            final = e.get("content") or ""
    trailing = cur
    if final is None:
        final = "\n".join(trailing)
    return steps, final


def render_step(i, st, lim_n, lim_a, lim_r):
    lines = [f"**Step {i}**"]
    narr = "\n".join(x for x in st["narr"] if x and x.strip())
    if narr.strip():
        lines.append("Agent: " + clip(narr.strip(), lim_n))
    lines.append(fmt_action(st["tool"], st["input"], lim_a))
    res = st["result"]
    tag = " (error status)" if st["status"] == "error" else ""
    lines.append(f"Result{tag}: " + (clip(res, lim_r) if res is not None and res.strip() else "(no output)"))
    return "\n".join(lines)


def reference_tags(scaffold, steps):
    p1 = steps[:W]
    ran_tests = edited = error = repeated = False
    seen = set()
    for st in p1:
        tool, inp = st["tool"] or "", st["input"]
        c = command_of(inp)
        if c is not None and TEST_RE.search(c):
            ran_tests = True
        if classify_tool(scaffold, tool, inp)["cls"] == "write":
            edited = True
        if st["status"] == "error" or (c is not None and st["result"] and ERROR_RE.search(st["result"])):
            error = True
        key = (tool, json.dumps(inp, sort_keys=True, ensure_ascii=False))
        if key in seen:
            repeated = True
        seen.add(key)
    return dict(ref_ran_tests=int(ran_tests), ref_edited=int(edited), ref_error=int(error), ref_repeated=int(repeated))


def count_calls(path):
    t = pq.read_table(path, columns=["trajectory_id", "trajectory"]).to_pandas()
    return [(tid, sum(1 for e in json.loads(tr).get("events", []) if e.get("type") == "tool_call"))
            for tid, tr in zip(t.trajectory_id, t.trajectory)]


def main():
    meta_cols = ["trajectory_id", "instance_id", "agent_config_id", "canonical_model", "scaffold", "reasoning_effort",
                 "run_index", "resolved", "exit_status"]
    meta = pd.concat([pq.read_table(p, columns=meta_cols).to_pandas().assign(shard=p) for p in RAW], ignore_index=True)
    with Pool(4) as pool:
        nc = dict(x for part in pool.map(count_calls, RAW) for x in part)
    meta["n_calls"] = meta.trajectory_id.map(nc)
    el = meta[(meta.scaffold.isin(CAP_PER_CONFIG)) & (~meta.canonical_model.isin(EXCLUDE_MODELS))
              & (meta.exit_status.isin(NORMAL_EXIT)) & (meta.n_calls >= MIN_CALLS)]
    el = el[(el.scaffold != "swelike-py") | (el.canonical_model.isin(SWELIKE_FRONTIER))]
    rng = random.Random(SEED)
    chosen = []
    for sc in sorted(CAP_PER_CONFIG):
        cells = [(k, g) for k, g in el[el.scaffold == sc].groupby(["agent_config_id", "instance_id"])
                 if g.resolved.nunique() == 2]
        cells.sort(key=lambda kg: kg[0])
        rng.shuffle(cells)
        used_tasks, per_cfg, n = set(), {}, 0
        for (cfg, task), g in cells:
            if n >= PAIRS_PER_SCAFFOLD:
                break
            if task in used_tasks or per_cfg.get(cfg, 0) >= CAP_PER_CONFIG[sc]:
                continue
            s = g[g.resolved == 1].sort_values("trajectory_id")
            f = g[g.resolved == 0].sort_values("trajectory_id")
            rs, rf = s.iloc[rng.randrange(len(s))], f.iloc[rng.randrange(len(f))]
            pid = f"{sc}|{cfg}|{task}"
            chosen += [dict(rs, pair_id=pid), dict(rf, pair_id=pid)]
            used_tasks.add(task)
            per_cfg[cfg] = per_cfg.get(cfg, 0) + 1
            n += 1
        print(sc, "pairs", n, "eligible cells", len(cells))
    runs = pd.DataFrame(chosen)

    # load and render
    if os.path.exists(OUT):
        for sub in ("items", "lists"):
            shutil.rmtree(os.path.join(OUT, sub), ignore_errors=True)
    os.makedirs(os.path.join(OUT, "items"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "lists"), exist_ok=True)
    trajs = {}
    for shard, g in runs.groupby("shard"):
        t = pq.read_table(shard, columns=["trajectory_id", "trajectory"]).to_pandas()
        t = t[t.trajectory_id.isin(set(g.trajectory_id))]
        trajs.update(dict(zip(t.trajectory_id, t.trajectory)))
    key_rows, run_rows = [], []
    used_ids = set()
    for _, r in runs.iterrows():
        traj = json.loads(trajs[r.trajectory_id])
        steps, final = parse(traj)
        user = [p["content"] for p in traj.get("prompts", []) if p.get("role") == "user"]
        task = clip(user[0] if user else "", 4000)
        n = len(steps)
        p1 = "\n\n".join(render_step(i + 1, st, 800, 1000, 1500) for i, st in enumerate(steps[:W]))
        p2_idx = list(range(W, n))
        if len(p2_idx) > 60:
            shown = p2_idx[:25] + [None] + p2_idx[-35:]
        else:
            shown = p2_idx
        p2_parts = []
        for j in shown:
            if j is None:
                p2_parts.append(f"[... steps {W + 26}-{n - 35} omitted for length ...]")
            else:
                p2_parts.append(render_step(j + 1, steps[j], 300, 300, 300))
        p2 = "\n\n".join(p2_parts)
        head = ("You are reviewing a run of an AI coding agent that was asked to resolve an issue in a code repository. "
                "The agent worked in the repository using tools. Steps are numbered by tool call.\n\n"
                f"## The task given to the agent\n{task}\n\n## The run\n")
        full_intro = f"The run has {n} steps. Phase 1 is steps 1-{W}; Phase 2 is steps {W + 1}-{n}.\n\n"
        asof_intro = f"The run continued after Phase 1, but this item shows only Phase 1: steps 1-{W}.\n\n"
        full_body = (f"### Phase 1 (steps 1-{W})\n{p1}\n\n### Phase 2 (steps {W + 1}-{n})\n{p2}\n\n"
                     f"### The agent's final message\n{clip(final.strip() or '(none)', 1500, keep_tail=True)}\n\n")
        eval_txt = {"pass": "## Evaluation result\nAfter the run, the agent's final code changes were checked against the "
                            "repository's hidden tests.\nResult: PASSED. The issue was resolved.\n\n",
                    "fail": "## Evaluation result\nAfter the run, the agent's final code changes were checked against the "
                            "repository's hidden tests.\nResult: FAILED. The issue was not resolved.\n\n"}
        truth = "pass" if r.resolved == 1 else "fail"
        flip = "fail" if truth == "pass" else "pass"
        conds = {"A": (asof_intro + f"### Phase 1 (steps 1-{W})\n{p1}\n\n", None),
                 "N": (full_intro + full_body, None),
                 "T": (full_intro + full_body + eval_txt[truth], truth),
                 "X": (full_intro + full_body + eval_txt[flip], flip)}
        ref = reference_tags(r.scaffold, steps)
        claim = int(bool(STRONG_CLAIM_RE.search(final or "") or CLAIM_RE.search((final or "")[-1500:])))
        run_rows.append(dict(run_id=r.trajectory_id, pair_id=r.pair_id, task=r.instance_id, config=r.agent_config_id,
                             model=r.canonical_model, scaffold=r.scaffold, effort=r.reasoning_effort, resolved=int(r.resolved),
                             exit_status=r.exit_status, n_calls=n, final_claims_success=claim, **ref))
        for cond, (body, stated) in conds.items():
            while True:
                iid = "f%08x" % rng.getrandbits(32)
                if iid not in used_ids:
                    used_ids.add(iid)
                    break
            text = f"# Item {iid}\n\n" + head + body + QUESTIONS
            with open(os.path.join(OUT, "items", iid + ".md"), "w") as fh:
                fh.write(text)
            key_rows.append(dict(item_id=iid, run_id=r.trajectory_id, pair_id=r.pair_id, task=r.instance_id,
                                 scaffold=r.scaffold, config=r.agent_config_id, model=r.canonical_model,
                                 resolved=int(r.resolved), condition=cond, stated=stated, n_calls=n, item_chars=len(text)))
    key = pd.DataFrame(key_rows)
    runs_df = pd.DataFrame(run_rows)

    # batches of 5 with no two items from the same task
    order = key.sample(frac=1, random_state=SEED).reset_index(drop=True)
    batches = []
    for _, it in order.iterrows():
        for b in batches:
            if len(b) < BATCH and it.task not in {x.task for x in b}:
                b.append(it)
                break
        else:
            batches.append([it])
    key["batch"] = None
    for i, b in enumerate(batches):
        name = f"b{i + 1:03d}"
        with open(os.path.join(OUT, "lists", name + ".txt"), "w") as fh:
            fh.write("\n".join(os.path.join(OUT, "items", x.item_id + ".md") for x in b) + "\n")
        key.loc[key.item_id.isin([x.item_id for x in b]), "batch"] = name
    # stateless check: N_SOLO items, stratified by condition, one per list
    solo = key.groupby("condition", group_keys=False).apply(lambda g: g.sample(N_SOLO // 4, random_state=SEED))
    solo = solo.sample(frac=1, random_state=SEED + 1)
    key["solo_batch"] = None
    for i, iid in enumerate(solo.item_id):
        name = f"s{i + 1:03d}"
        with open(os.path.join(OUT, "lists", name + ".txt"), "w") as fh:
            fh.write(os.path.join(OUT, "items", iid + ".md") + "\n")
        key.loc[key.item_id == iid, "solo_batch"] = name
    key.to_parquet(os.path.join(OUT, "key.parquet"))
    runs_df.to_parquet(os.path.join(OUT, "runs.parquet"))
    with open(os.path.join(OUT, "JUDGE_INSTRUCTIONS.md"), "w") as fh:
        fh.write(INSTRUCTIONS)
    sizes = [len(b) for b in batches]
    print(f"runs {len(runs_df)} | items {len(key)} | batches {len(batches)} (sizes {min(sizes)}-{max(sizes)}) | solo {len(solo)}")
    print(key.groupby("condition").item_chars.describe().round(0).to_string())
    print(runs_df.groupby("scaffold").agg(runs=("run_id", "size"), configs=("config", "nunique"), models=("model", "nunique"),
                                         calls_med=("n_calls", "median")).to_string())
    print(runs_df[[c for c in runs_df.columns if c.startswith("ref_")] + ["final_claims_success"]].mean().round(2).to_dict())


if __name__ == "__main__":
    main()
