"""Integrity audit of every judge subagent transcript: list each tool call that is not (a) a Read of the judge
instructions, a batch list file or an item file, or (b) a Write of the judge's own output file. Flags any access to
answer keys (key.parquet, *_key*, batches.json) or to other judges' outputs."""
import json, glob, os, re, sys, collections
ROOT = "/root/.claude/projects/-home-user-judgement/5d2cedae-a17e-502c-b4bd-904fff55799e/subagents/workflows"
ALLOWED_READ = re.compile(r"/home/user/data/(hindsight|decisions|dashboard)/(JUDGE_INSTRUCTIONS[^/]*\.md|[A-Z0-9_]*INSTRUCTIONS[^/]*\.md|lists/[a-z]\d+\.txt|items/[^/]+\.md|exp2/[^/]+\.md|[a-z_]*items?/[^/]+\.md)$")
ALLOWED_WRITE = re.compile(r"/home/user/data/(hindsight|decisions|dashboard)/out/[^/]+/[^/]+\.json$")
KEYLIKE = re.compile(r"key\.parquet|_key|batches\.json|/out/")
summary = collections.Counter(); flagged = []
for f in sorted(glob.glob(f"{ROOT}/*/agent-*.jsonl")):
    wf = f.split("/")[-2]
    for line in open(f):
        try: ev = json.loads(line)
        except Exception: continue
        msg = ev.get("message") or {}
        if msg.get("role") != "assistant": continue
        for b in msg.get("content") or []:
            if not isinstance(b, dict) or b.get("type") != "tool_use": continue
            name, inp = b.get("name"), b.get("input") or {}
            p = str(inp.get("file_path") or inp.get("path") or inp.get("pattern") or inp.get("command") or "")
            ok = (name == "Read" and ALLOWED_READ.search(p)) or (name in ("Write", "Edit") and ALLOWED_WRITE.search(p)) or (name == "Bash" and re.fullmatch(r"cat /home/user/data/\w+/JUDGE_INSTRUCTIONS\.md", p.strip())) or name in ("StructuredOutput", "SubagentHandback", "mcp__claude-code-remote__SubagentHandback")
            summary[(name, bool(ok))] += 1
            if not ok:
                flagged.append(dict(workflow=wf, agent=os.path.basename(f), tool=name, arg=p[:160], keylike=bool(KEYLIKE.search(p)) and name not in ("Write", "Edit")))
print("tool calls by (tool, allowed):", dict(summary))
print("non-allowed calls:", len(flagged), " of which touch key/answer/output files (non-Write):", sum(x["keylike"] for x in flagged))
for x in flagged: print(x)
