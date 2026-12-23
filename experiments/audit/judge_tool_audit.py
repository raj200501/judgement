"""Integrity audit of every judge subagent transcript (Exp 1-4, 6-8, 9 and 9b-9e, Haiku and Opus).

Covers the workflow-launched judges (subagents/workflows/*/agent-*.jsonl) and the judges launched one by one before the
workflow scripts existed (the first Exp 1 batches, subagents/agent-*.jsonl). For each tool call, it is "allowed" if it is (a) a Read of the judge instructions, a batch list file or an item file,
(b) a Write/Edit of a judge output file, (c) `cat` of the instructions file, or (d) a hand-back/structured-output call.
Everything else is listed. Separately it flags any call that touches an answer key (key.parquet, *_key*, batches.json)
or another judge's output (/out/ read by a non-Write tool), and, for judges whose prompt names a batch, any item file
read that is not on that batch's own list (a protocol deviation, not an outcome leak: item files are outcome-blinded).

Usage: python judge_tool_audit.py [transcript_root]
"""
import json, glob, os, re, sys, collections

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or "/home/user/data"
ROOT = sys.argv[1] if len(sys.argv) > 1 else \
    "/root/.claude/projects/-home-user-judgement/5d2cedae-a17e-502c-b4bd-904fff55799e/subagents/workflows"
EXPS = "hindsight|decisions|dashboard|implicit|implicit7|debias|frontier"
# The patterns below match paths as recorded in the judge transcripts, which all used /home/user/data, so they keep
# that root whatever JUDGEMENT_DATA is.
ALLOWED_READ = re.compile(rf"/home/user/data/({EXPS})/(JUDGE_INSTRUCTIONS[^/]*\.md|[A-Z0-9_]*INSTRUCTIONS[^/]*\.md|"
                          rf"lists/[a-z]\d+\.txt|items/[^/]+\.md|items_(fc|patch|rationale)/[^/]+\.md|exp2/[^/]+\.md|[a-z_]*items?/[^/]+\.md)$")
ALLOWED_WRITE = re.compile(rf"/home/user/data/({EXPS})/out/[^/]+/[^/]+\.json$")
KEYLIKE = re.compile(r"key\.parquet|_key|batches\.json|/out/")
PROMPT_DIR = re.compile(rf"/home/user/data/({EXPS})/")
PROMPT_BATCH = re.compile(r"<BATCH>\s*=\s*([a-z]\d+)")
PROMPT_MODEL = re.compile(r"<MODEL>\s*=\s*([a-z_]+)")

SESSION = os.path.dirname(os.path.dirname(ROOT.rstrip("/")))  # .../<session>, holding subagents/
FILES = sorted(glob.glob(f"{ROOT}/*/agent-*.jsonl")) + sorted(glob.glob(f"{SESSION}/subagents/agent-*.jsonl"))
OUT_PATH = re.compile(rf"/home/user/data/({EXPS})/out/[^/]+/([a-z]\d+)\.json$")

summary = collections.Counter(); per_exp = collections.Counter(); flagged = []; offlist = []
n_agents = collections.Counter()
for f in FILES:
    wf = f.split("/")[-2]
    events = []
    for line in open(f):
        try: events.append(json.loads(line))
        except Exception: continue
    prompt = ""; calls = []
    for ev in events:
        msg = ev.get("message") or {}
        if msg.get("role") == "user" and not prompt:
            c = msg.get("content")
            prompt = c if isinstance(c, str) else " ".join(x.get("text", "") for x in (c or []) if isinstance(x, dict))
        if msg.get("role") == "assistant":
            calls += [b for b in (msg.get("content") or []) if isinstance(b, dict) and b.get("type") == "tool_use"]
    # A judge is a transcript whose prompt assigns a batch, or that writes a judge output file. Audit, ideation and
    # analysis agents do neither and are skipped (they may run code and read keys).
    writes = [OUT_PATH.search(str((b.get("input") or {}).get("file_path", ""))) for b in calls if b.get("name") in ("Write", "Edit")]
    writes = [w for w in writes if w]
    b = PROMPT_BATCH.search(prompt); m = PROMPT_DIR.search(prompt); mm = PROMPT_MODEL.search(prompt)
    model = mm.group(1) if mm else None
    if not (b or writes):
        n_agents["not a judge (skipped)"] += 1
        continue
    exp = writes[0].group(1) if writes else (m.group(1) if m else "unknown")
    batch = b.group(1) if b else (writes[0].group(2) if writes else None)
    lists_exp = exp
    if exp == "frontier" and batch:  # Exp 9 labels (b), the stateless check (s), Exp 9b (g), 9c (p), 9d (r) and the
        # single-call rerun, one item per judge (u, Exp 9e) share a folder
        exp = {"g": "frontier_9b", "s": "frontier_solo", "p": "frontier_9c", "r": "frontier_9d",
               "u": "frontier_9e"}.get(batch[0], "frontier")
    listed = None
    lp = f"{DATA_ROOT}/{lists_exp}/lists/{batch}.txt"
    if batch and os.path.exists(lp):
        listed = {os.path.basename(x.strip()) for x in open(lp) if x.strip()}
    n_agents[exp] += 1
    for blk in calls:
        name, inp = blk.get("name"), blk.get("input") or {}
        p = str(inp.get("file_path") or inp.get("path") or inp.get("pattern") or inp.get("command") or "")
        ok = (name == "Read" and ALLOWED_READ.search(p)) or (name in ("Write", "Edit") and ALLOWED_WRITE.search(p)) \
            or (name == "Bash" and re.fullmatch(r"cat /home/user/data/\w+/(JUDGE|FORECAST|PATCH|RATIONALE)_INSTRUCTIONS\.md", p.strip())) \
            or name in ("StructuredOutput", "SubagentHandback", "mcp__claude-code-remote__SubagentHandback")
        summary[(name, bool(ok))] += 1
        per_exp[(exp, bool(ok))] += 1
        if not ok:
            flagged.append(dict(workflow=wf, agent=os.path.basename(f), exp=exp, batch=batch, model=model, tool=name, arg=p[:160],
                                keylike=bool(KEYLIKE.search(p)) and name not in ("Write", "Edit")))
        if name == "Read" and listed is not None and re.search(r"/items(_fc|_patch)?/", p) and os.path.basename(p) not in listed:
            offlist.append(dict(workflow=wf, agent=os.path.basename(f), exp=exp, batch=batch, model=model, arg=p[:160],
                                file_exists=os.path.exists(p)))

print("judge transcripts by experiment (workflow judges and the early Exp 1 judges run as single agents):", dict(n_agents))
print("tool calls by (tool, allowed):", dict(summary))
print("tool calls by (experiment, allowed):", dict(per_exp))
print("non-allowed calls:", len(flagged), " of which touch key/answer/output files (non-Write):",
      sum(x["keylike"] for x in flagged))
print("item files read that are not on the judge's own batch list:", len(offlist))
for x in flagged: print(x)
for x in offlist: print("OFF-LIST", x)
