"""Integrity audit of every judge subagent transcript (Exp 1-4, 6, 7, 8, Haiku and Opus).

For each tool call, it is "allowed" if it is (a) a Read of the judge instructions, a batch list file or an item file,
(b) a Write/Edit of a judge output file, (c) `cat` of the instructions file, or (d) a hand-back/structured-output call.
Everything else is listed. Separately it flags any call that touches an answer key (key.parquet, *_key*, batches.json)
or another judge's output (/out/ read by a non-Write tool), and, for judges whose prompt names a batch, any item file
read that is not on that batch's own list (a protocol deviation, not an outcome leak: item files are outcome-blinded).

Usage: python judge_tool_audit.py [transcript_root]
"""
import json, glob, os, re, sys, collections

ROOT = sys.argv[1] if len(sys.argv) > 1 else \
    "/root/.claude/projects/-home-user-judgement/5d2cedae-a17e-502c-b4bd-904fff55799e/subagents/workflows"
EXPS = "hindsight|decisions|dashboard|implicit|implicit7|debias"
ALLOWED_READ = re.compile(rf"/home/user/data/({EXPS})/(JUDGE_INSTRUCTIONS[^/]*\.md|[A-Z0-9_]*INSTRUCTIONS[^/]*\.md|"
                          rf"lists/[a-z]\d+\.txt|items/[^/]+\.md|exp2/[^/]+\.md|[a-z_]*items?/[^/]+\.md)$")
ALLOWED_WRITE = re.compile(rf"/home/user/data/({EXPS})/out/[^/]+/[^/]+\.json$")
KEYLIKE = re.compile(r"key\.parquet|_key|batches\.json|/out/")
PROMPT_DIR = re.compile(rf"/home/user/data/({EXPS})/")
PROMPT_BATCH = re.compile(r"<BATCH>\s*=\s*([a-z]\d+)")

summary = collections.Counter(); per_exp = collections.Counter(); flagged = []; offlist = []
n_agents = collections.Counter()
for f in sorted(glob.glob(f"{ROOT}/*/agent-*.jsonl")):
    wf = f.split("/")[-2]
    exp = batch = None; listed = None
    for line in open(f):
        try: ev = json.loads(line)
        except Exception: continue
        msg = ev.get("message") or {}
        if msg.get("role") == "user" and exp is None:
            c = msg.get("content")
            text = c if isinstance(c, str) else " ".join(x.get("text", "") for x in (c or []) if isinstance(x, dict))
            m, b = PROMPT_DIR.search(text), PROMPT_BATCH.search(text)
            if m:
                exp = m.group(1)
                if b:
                    batch = b.group(1)
                    lp = f"/home/user/data/{exp}/lists/{batch}.txt"
                    if os.path.exists(lp):
                        listed = {os.path.basename(x.strip()) for x in open(lp) if x.strip()}
            continue
        if msg.get("role") != "assistant": continue
        for b in msg.get("content") or []:
            if not isinstance(b, dict) or b.get("type") != "tool_use": continue
            name, inp = b.get("name"), b.get("input") or {}
            p = str(inp.get("file_path") or inp.get("path") or inp.get("pattern") or inp.get("command") or "")
            ok = (name == "Read" and ALLOWED_READ.search(p)) or (name in ("Write", "Edit") and ALLOWED_WRITE.search(p)) \
                or (name == "Bash" and re.fullmatch(r"cat /home/user/data/\w+/JUDGE_INSTRUCTIONS\.md", p.strip())) \
                or name in ("StructuredOutput", "SubagentHandback", "mcp__claude-code-remote__SubagentHandback")
            if exp is None:  # not a judge: audit, ideation or analysis agents, which may use Bash freely
                continue
            summary[(name, bool(ok))] += 1
            per_exp[(exp, bool(ok))] += 1
            if not ok:
                flagged.append(dict(workflow=wf, agent=os.path.basename(f), exp=exp, batch=batch, tool=name, arg=p[:160],
                                    keylike=bool(KEYLIKE.search(p)) and name not in ("Write", "Edit")))
            if name == "Read" and listed is not None and "/items/" in p and os.path.basename(p) not in listed:
                offlist.append(dict(workflow=wf, agent=os.path.basename(f), exp=exp, batch=batch, arg=p[:160],
                                    file_exists=os.path.exists(p)))
    n_agents[exp or "not a judge (skipped)"] += 1

print("transcripts by experiment dir named in the prompt:", dict(n_agents))
print("tool calls by (tool, allowed):", dict(summary))
print("tool calls by (experiment, allowed):", dict(per_exp))
print("non-allowed calls:", len(flagged), " of which touch key/answer/output files (non-Write):",
      sum(x["keylike"] for x in flagged))
print("item files read that are not on the judge's own batch list:", len(offlist))
for x in flagged: print(x)
for x in offlist: print("OFF-LIST", x)
