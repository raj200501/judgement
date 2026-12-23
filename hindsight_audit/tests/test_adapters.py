"""Adapters, each with a small inline fixture; plus a check against real SWE-rebench files when they are present."""
import glob
import json
import math
import os

import pytest

from hindsight_audit import find_twins
from hindsight_audit.adapters import (atif_to_run, chat_to_run, format_call, otel_to_runs, prompt_hash, read_atif,
                                      read_chat, read_otel, read_rebench, rebench_to_run)
from hindsight_audit.io import task_id

LS = format_call("bash", {"command": "ls"})


def test_format_call_is_canonical():
    assert LS == 'bash {"command": "ls"}'
    assert format_call("bash", '{"command":"ls"}') == LS == format_call("bash", {"command": "ls"})
    assert format_call("f", '{"b": 1, "a": 2}') == 'f {"a": 2, "b": 1}'
    assert format_call("f", "not json") == "f not json"
    assert format_call("f", '"ls"') == "f ls"
    assert format_call("f", None) == format_call("f", {}) == format_call("f", "") == "f"


# ------------------------------------------------------------------------------------------------------------- OTel
def _av(v):
    if isinstance(v, bool):
        return {"boolValue": v}
    if isinstance(v, int):
        return {"intValue": str(v)}
    return {"stringValue": v}


def _span(trace, sid, name, start, attrs, parent=None, events=(), status=None):
    sp = {"traceId": trace, "spanId": sid, "name": name, "startTimeUnixNano": str(start),
          "endTimeUnixNano": str(start + 50), "attributes": [{"key": k, "value": _av(v)} for k, v in attrs.items()]}
    if parent:
        sp["parentSpanId"] = parent
    if events:
        sp["events"] = [{"name": "e", "timeUnixNano": str(start + 1),
                         "attributes": [{"key": k, "value": _av(v)} for k, v in ev.items()]} for ev in events]
    if status:
        sp["status"] = status
    return sp


A, B = "a" * 32, "b" * 32
OTEL = {"resourceSpans": [
    {"resource": {"attributes": [{"key": "service.name", "value": {"stringValue": "agent"}}]},
     "scopeSpans": [{"scope": {"name": "x"}, "spans": [
         _span(A, "a0", "invoke_agent", 1000, {"gen_ai.operation.name": "invoke_agent", "app.task": "t1",
                                               "app.success": True}),
         _span(A, "a1", "chat", 1100, {"gen_ai.operation.name": "chat",
                                       "gen_ai.input.messages": json.dumps([{"role": "user", "parts": [
                                           {"type": "text", "content": "Fix the bug"}]}]),
                                       "gen_ai.output.messages": json.dumps([{"role": "assistant", "parts": [
                                           {"type": "text", "content": "I will list files."},
                                           {"type": "tool_call", "id": "c1", "name": "bash"}]}])}, parent="a0"),
         # listed before the earlier tool span: steps must follow start time, not file order
         _span(A, "a3", "execute_tool read_file", 1300, {"gen_ai.operation.name": "execute_tool",
                                                         "gen_ai.tool.name": "read_file",
                                                         "gen_ai.tool.call.arguments": '{"path": "a.py"}',
                                                         "gen_ai.tool.call.result": "x = 1"}, parent="a0"),
         _span(A, "a2", "execute_tool bash", 1200, {"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": "bash",
                                                    "gen_ai.tool.call.arguments": '{"command": "ls"}',
                                                    "gen_ai.tool.call.result": "a.py"}, parent="a0"),
         _span(A, "a4", "chat", 1400, {"gen_ai.operation.name": "chat", "gen_ai.output.messages": json.dumps(
             [{"role": "assistant", "parts": [{"type": "text", "content": "Done."}]}])}, parent="a0"),
     ]}]},
    {"resource": {"attributes": [{"key": "app.success", "value": {"stringValue": "failure"}},
                                 {"key": "app.task", "value": {"stringValue": "t1"}},
                                 {"key": "service.version", "value": {"stringValue": "v2"}}]},
     "scopeSpans": [{"spans": [
         # no gen_ai.operation.name: recognized by name; arguments and result in span events
         _span(B, "b1", "execute_tool bash", 2000, {}, events=[{"gen_ai.tool.call.arguments": '{"command": "ls"}'},
                                                              {"gen_ai.tool.call.result": "a.py"}]),
         _span(B, "b2", "read_file", 2100, {"openinference.span.kind": "TOOL", "tool.name": "read_file",
                                            "input.value": '{"path": "b.py"}', "output.value": "y = 2"}),
         _span(B, "b3", "run_tests", 2200, {"judgment.span_kind": "tool", "judgment.input": '{"cmd": "pytest"}',
                                            "judgment.output": '"1 failed"'}),
         _span(B, "b4", "execute_tool bash", 2300, {"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": "bash"},
               status={"code": 2, "message": "timeout"}),
         _span(B, "b5", "grep", 2400, {"judgment.span_kind": "tool", "gen_ai.tool.name": "grep",
                                       "gen_ai.tool.call.arguments": '{"pattern": "x"}', "judgment.input": '{"p": "no"}',
                                       "gen_ai.tool.call.result": "a.py:1", "judgment.output": '"no"'}),
         _span(B, "b6", "judgment llm", 2500, {"judgment.span_kind": "llm", "judgment.output": '"text"'}),
     ]}]},
]}


def test_otel_mapping():
    runs = otel_to_runs(OTEL, outcome_key="app.success", task_key="app.task")
    a, b = runs
    assert (a.id, b.id) == (A, B)
    assert [(s.action, s.observation) for s in a.steps] == [(LS, "a.py"), ('read_file {"path": "a.py"}', "x = 1")]
    assert a.steps[0].thought == "I will list files." and a.steps[1].thought == ""
    assert a.steps[0].t == pytest.approx(1200e-9) and a.meta["final_text"] == "Done."
    assert a.meta["task_text"] == "Fix the bug" and "task_text" not in b.meta     # the prompt, when the trace has one
    assert b.meta["final_text"] == "text"                  # a judgeval llm span after the last tool span
    assert (a.outcome, b.outcome) == (1.0, 0.0)           # root-span attribute; resource attribute
    assert task_id(a) == task_id(b) == "t1" and a.group == "t1"
    assert [(s.action, s.observation) for s in b.steps] == [
        (LS, "a.py"),                                       # from span events
        ('read_file {"path": "b.py"}', "y = 2"),            # OpenInference input.value / output.value
        ('run_tests {"cmd": "pytest"}', "1 failed"),        # judgeval judgment.input / judgment.output
        ("bash", "[error] timeout"),                        # no result, error status
        ('grep {"pattern": "x"}', "a.py:1"),                # gen_ai.tool.* wins over judgment.*
    ]
    # the two runs share an identical first step and have opposite outcomes: one twin pair with k = 1
    assert [(p.k, runs[p.success].id) for p in find_twins(runs, min_shared=1)] == [(1, A)]


def test_otel_defaults_and_files(tmp_path):
    runs = otel_to_runs(OTEL, group_keys=("service.version",))
    a, b = runs
    assert task_id(a).startswith("prompt-")                 # hash of the first inference span's input
    assert task_id(b) == B                                  # no task key and no prompt: the trace id
    assert math.isnan(a.outcome) and b.group == B + "|v2" and a.group == task_id(a) + "|"
    # one export object per line (collector file exporter), spans of a trace split across lines
    rs = OTEL["resourceSpans"]
    p = tmp_path / "otel.jsonl"
    p.write_text("\n".join(json.dumps({"resourceSpans": [r]}) for r in rs) + "\n")
    again = read_otel(p, outcome_key="app.success", task_key="app.task")
    assert [len(r.steps) for r in again] == [2, 5]


# --------------------------------------------------------------------------------------------------------- judgeval
SYSTEM = "You are a coding agent. Fix the issue in the repository."


def _judgeval_session(session, issue, results, success, n0):
    """The request traces of one agent session as judgeval 1.24 records them (checked against its source): per
    request, a root span with judgment.session_id; the Anthropic wrapper's llm span, ANTHROPIC_API_CALL with
    judgment.span_kind llm, gen_ai.prompt = the request's keyword arguments as JSON and gen_ai.completion = the
    response message as JSON; and the @observe tool span, named after the function, with judgment.span_kind tool,
    judgment.input = its arguments as JSON and judgment.output = its return value (a string is stored as it is).
    The outcome is on the root span of the last request."""
    docs, history = [], [{"role": "user", "content": issue}]
    commands = ["cat ISSUE.md", "grep -rn def src/", "python -m pytest -q"]
    for i in range(len(commands) + 1):
        trace, t = f"{n0 + i:032x}", (n0 + i) * 10**12
        last = i == len(commands)
        content = [{"type": "text", "text": "Tests pass." if success else "Tests fail."}] if last else [
            {"type": "text", "text": f"Next: {commands[i]}"},
            {"type": "tool_use", "id": f"toolu_{i}", "name": "bash", "input": {"command": commands[i]}}]
        request = {"model": "m", "system": SYSTEM, "max_tokens": 1024, "messages": history}
        message = {"id": f"msg_{i}", "type": "message", "role": "assistant", "content": content,
                   "stop_reason": "end_turn" if last else "tool_use"}
        root = {"judgment.span_kind": "span", "judgment.session_id": session}
        if last:
            root["app.success"] = success
        spans = [_span(trace, "s0", "agent_turn", t, root),
                 _span(trace, "s1", "ANTHROPIC_API_CALL", t + 10, {
                     "judgment.span_kind": "llm", "judgment.llm.model": "m", "judgment.session_id": session,
                     "gen_ai.prompt": json.dumps(request), "gen_ai.completion": json.dumps(message)}, parent="s0")]
        if not last:
            spans.append(_span(trace, "s2", "bash", t + 20, {
                "judgment.span_kind": "tool", "judgment.session_id": session,
                "judgment.input": json.dumps({"command": commands[i]}), "judgment.output": results[i]}, parent="s0"))
            history = history + [{"role": "assistant", "content": content}, {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": f"toolu_{i}", "content": results[i]}]}]
        docs.append({"resourceSpans": [{"resource": {"attributes": []}, "scopeSpans": [
            {"scope": {"name": "judgeval"}, "spans": spans}]}]})
    return docs


JUDGEVAL = (_judgeval_session("s-a1", "Fix paginate()", ["issue a", "src/x.py:1", "3 passed"], True, 1) +
            _judgeval_session("s-a2", "Fix paginate()", ["issue a", "src/x.py:1", "1 failed"], False, 11) +
            _judgeval_session("s-b1", "Fix to_utc()", ["issue b", "src/y.py:2", "2 passed"], True, 21))


def test_judgeval_sessions():
    runs = otel_to_runs(JUDGEVAL, run_key="judgment.session_id", outcome_key="app.success")
    assert [(r.id, r.outcome, len(r.steps)) for r in runs] == [("s-a1", 1.0, 3), ("s-a2", 0.0, 3), ("s-b1", 1.0, 3)]
    a1, a2, b1 = runs
    assert [(s.action, s.observation, s.thought) for s in a1.steps] == [
        ('bash {"command": "cat ISSUE.md"}', "issue a", "Next: cat ISSUE.md"),
        ('bash {"command": "grep -rn def src/"}', "src/x.py:1", "Next: grep -rn def src/"),
        ('bash {"command": "python -m pytest -q"}', "3 passed", "Next: python -m pytest -q")]
    assert (a1.meta["final_text"], a2.meta["final_text"]) == ("Tests pass.", "Tests fail.")
    # the task: the system prompt and first user message, the same in every request of a session
    assert a1.meta["task_text"] == SYSTEM + "\n\nFix paginate()" and b1.meta["task_text"].endswith("Fix to_utc()")
    assert task_id(a1) == task_id(a2) != task_id(b1)
    assert task_id(a1) == prompt_hash([{"role": "system", "content": SYSTEM},
                                       {"role": "user", "content": "Fix paginate()"}])
    assert [(p.k, runs[p.success].id) for p in find_twins(runs, min_shared=2)] == [(2, "s-a1")]


def _llm_then_tool(llm):
    """One trace: a judgeval llm span with the given attributes, then a tool span."""
    spans = [_span(A, "l1", "API_CALL", 100, dict(llm, **{"judgment.span_kind": "llm"})),
             _span(A, "t1", "bash", 200, {"judgment.span_kind": "tool", "judgment.input": '{"command": "ls"}',
                                          "judgment.output": "a.py"})]
    run, = otel_to_runs({"resourceSpans": [{"scopeSpans": [{"spans": spans}]}]})
    return run


@pytest.mark.parametrize("prompt, completion", [
    # OpenAI chat completions: system message in messages; the response's choices[].message.content
    ({"model": "m", "messages": [{"role": "system", "content": "Be brief."}, {"role": "user", "content": "Fix bug 2"}]},
     {"id": "c", "object": "chat.completion", "choices": [{"index": 0, "message": {
         "role": "assistant", "content": "Listing files.", "tool_calls": [{"id": "x", "type": "function"}]}}]}),
    # OpenAI Responses: instructions and input; the text of the output's message items, not its function calls
    ({"model": "m", "instructions": "Be brief.", "input": [{"role": "user", "content": [
        {"type": "input_text", "text": "Fix bug 2"}]}]},
     {"id": "r", "object": "response", "output": [
         {"type": "reasoning", "summary": []},
         {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "Listing files."}]},
         {"type": "function_call", "name": "bash", "arguments": "{}"}]}),
    # a streamed response: judgeval stores the accumulated text, not JSON; Google: contents and system_instruction
    ({"model": "m", "contents": [{"role": "user", "parts": [{"text": "Fix bug 2"}]}],
      "config": {"system_instruction": "Be brief."}}, "Listing files."),
])
def test_judgeval_completion_shapes(prompt, completion):
    run = _llm_then_tool({"gen_ai.prompt": json.dumps(prompt),
                          "gen_ai.completion": completion if isinstance(completion, str) else json.dumps(completion)})
    assert run.steps[0].thought == "Listing files." and run.steps[0].observation == "a.py"
    assert run.meta["task_text"] == "Be brief.\n\nFix bug 2" and task_id(run).startswith("prompt-")


def test_judgeval_claude_agent_sdk_spans():
    """The Claude Agent SDK integration records llm spans with judgment.input (a list of messages) and
    judgment.output (the assistant messages), and tool results as JSON."""
    out = [{"role": "assistant", "content": [{"type": "thinking", "thinking": "hm", "signature": "s"},
                                             {"type": "text", "text": "Listing files."},
                                             {"type": "tool_use", "id": "t", "name": "Bash", "input": {}}]}]
    run = _llm_then_tool({"judgment.input": json.dumps([{"content": "Fix bug 3", "role": "user"}]),
                          "judgment.output": json.dumps(out)})
    assert run.steps[0].thought == "Listing files." and run.meta["task_text"] == "Fix bug 3"
    blocks = _span(A, "t2", "Read", 300, {"judgment.span_kind": "tool", "judgment.input": '{"path": "a.py"}',
                                          "judgment.output": json.dumps([{"type": "text", "text": "x = 1"}])})
    run, = otel_to_runs({"resourceSpans": [{"scopeSpans": [{"spans": [blocks]}]}]})
    assert run.steps[0].observation == "x = 1"


# ---------------------------------------------------------------------------------------------------------- rebench
REBENCH = {
    "schema_version": "1.0", "trajectory_id": "tid-1", "instance_id": "org__repo-1",
    "participant": {"key": "cfg-a"}, "evaluation": {"resolved": True},
    "events": [
        {"seq": 0, "type": "prompt", "messages": []},
        {"seq": 1, "type": "assistant_message", "content": "I will list files."},
        {"seq": 2, "type": "tool_call", "tool": "bash", "input": {"command": "ls"}, "tool_call_id": "c1"},
        {"seq": 3, "type": "tool_call", "tool": "read", "input": {"path": "a.py"}, "tool_call_id": "c2"},
        {"seq": 4, "type": "tool_result", "tool_call_id": "c2", "content": "x = 1", "status": "success"},
        {"seq": 5, "type": "tool_result", "tool_call_id": "c1", "content": "a.py", "status": "success"},
        {"seq": 6, "type": "tool_call", "tool": "bash", "input": {"command": "pytest"}, "tool_call_id": "c3"},
        {"seq": 7, "type": "tool_result", "content": None, "error": "timeout", "status": "error"},
        {"seq": 8, "type": "file_change", "changes": [{"path": "a.py", "kind": "update"}], "status": "completed"},
        {"seq": 9, "type": "tool_call", "tool": "bash", "input": {"command": "cat a.py"}, "tool_call_id": "c4"},
        {"seq": 10, "type": "tool_result", "tool_call_id": "c4", "content": None, "content_sha256": "ab12",
         "status": "success"},
        {"seq": 11, "type": "assistant_message", "content": "Done."},
        {"seq": 12, "type": "final_message", "content": "Fixed."},
    ]}


def test_rebench_mapping(tmp_path):
    r = rebench_to_run(json.dumps(REBENCH))
    assert (r.id, task_id(r), r.group, r.outcome, r.meta["agent"]) == ("tid-1", "org__repo-1", "org__repo-1|cfg-a",
                                                                       1.0, "cfg-a")
    assert [(s.action, s.observation) for s in r.steps] == [
        (LS, "a.py"), ('read {"path": "a.py"}', "x = 1"), ('bash {"command": "pytest"}', "timeout"),
        ('file_change [{"kind": "update", "path": "a.py"}]', "completed"),
        ('bash {"command": "cat a.py"}', "[content omitted; sha256 ab12]")]
    assert r.steps[0].thought == "I will list files." and r.meta["final_text"] == "Done.\n\nFixed."
    assert "task_text" not in r.meta                        # the prompt event has no messages
    events = [dict(REBENCH["events"][0], messages=[{"role": "system", "content": "Be careful.", "status": "ok"},
                                                   {"role": "user", "content": "Fix org/repo#1", "status": "ok"}])]
    with_prompt = rebench_to_run(dict(REBENCH, events=events + REBENCH["events"][1:]))
    assert with_prompt.meta["task_text"] == "Be careful.\n\nFix org/repo#1"
    top = rebench_to_run(dict(REBENCH, prompts=[{"role": "user", "content": "Fix it", "status": "ok"}]))
    assert top.meta["task_text"] == "Fix it"
    # fallbacks for fields the JSON lacks (as from the parquet columns)
    bare = {k: v for k, v in REBENCH.items() if k not in ("evaluation", "participant", "trajectory_id")}
    r2 = rebench_to_run(bare, resolved=0, agent="cfg-b", run_id="x")
    assert (r2.id, r2.outcome, r2.group) == ("x", 0.0, "org__repo-1|cfg-b")
    p = tmp_path / "trajs.jsonl"
    p.write_text(json.dumps(REBENCH) + "\n" + json.dumps(bare) + "\n")
    assert [len(x.steps) for x in read_rebench(p)] == [5, 5]


DATA = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")   # local copies of the datasets
REBENCH_DATA = sorted(glob.glob(os.path.join(DATA, "swe_rebench_lb", "python_spring2026", "*.parquet")))


@pytest.mark.skipif(not REBENCH_DATA, reason="SWE-rebench leaderboard parquet files not present")
def test_rebench_real_parquet():
    pq = pytest.importorskip("pyarrow.parquet")
    path = REBENCH_DATA[0]
    runs = read_rebench(path, limit=30)
    rows = []
    for batch in pq.ParquetFile(path).iter_batches(batch_size=30, columns=[
            "trajectory_id", "instance_id", "agent_config_id", "resolved", "trajectory"]):
        rows = batch.to_pylist()
        break
    assert len(runs) == len(rows) == 30
    answered = total = 0
    for run, row in zip(runs, rows):
        assert run.id == row["trajectory_id"] and task_id(run) == row["instance_id"]
        assert run.outcome == float(row["resolved"]) and run.meta["agent"] == row["agent_config_id"]
        ev = json.loads(row["trajectory"])["events"]
        assert len(run.steps) == sum(e["type"] in ("tool_call", "file_change", "agent_step") for e in ev)
        answered += sum(bool(s.observation) for s in run.steps)
        total += len(run.steps)
    assert total > 0 and answered / total > 0.8
    assert all(len(run.meta.get("task_text", "")) > 100 for run in runs)       # every trajectory holds its prompt


# ------------------------------------------------------------------------------------------------------------- chat
CHAT = [
    {"role": "system", "content": "You are a coding agent."},
    {"role": "user", "content": "Fix bug 1"},
    {"role": "assistant", "content": "Looking.", "tool_calls": [
        {"id": "call_1", "type": "function", "function": {"name": "bash", "arguments": "{\"command\": \"ls\"}"}},
        {"id": "call_2", "type": "function", "function": {"name": "read", "arguments": "{\"path\": \"a.py\"}"}}]},
    {"role": "tool", "tool_call_id": "call_2", "content": "x = 1"},
    {"role": "tool", "tool_call_id": "call_1", "content": [{"type": "text", "text": "a.py"}]},
    {"role": "assistant", "content": "All done."},
]


def test_chat_mapping(tmp_path):
    r = chat_to_run(CHAT, "run-1", outcome=1)
    assert [(s.action, s.observation, s.thought) for s in r.steps] == [
        (LS, "a.py", "Looking."), ('read {"path": "a.py"}', "x = 1", "")]
    assert r.meta["final_text"] == "All done." and r.outcome == 1.0
    assert r.meta["task_text"] == "You are a coding agent.\n\nFix bug 1"
    assert chat_to_run(CHAT, "x", meta={"task_text": "mine"}).meta["task_text"] == "mine"
    other = chat_to_run(CHAT[:2] + [{"role": "assistant", "content": "", "tool_calls": [
        {"id": "z", "function": {"name": "bash", "arguments": "{}"}}]}], "run-2")
    assert task_id(r) == task_id(other) and task_id(r).startswith("prompt-")   # same prompt -> same task
    # tool_use / tool_result content blocks and the legacy function_call field
    blocks = [{"role": "user", "content": "Fix bug 1"},
              {"role": "assistant", "content": [{"type": "text", "text": "Listing."},
                                                {"type": "tool_use", "id": "tu1", "name": "bash",
                                                 "input": {"command": "ls"}}]},
              {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "tu1",
                                            "content": [{"type": "text", "text": "a.py"}]}]},
              {"role": "assistant", "content": None, "function_call": {"name": "submit", "arguments": "{}"}},
              {"role": "function", "name": "submit", "content": "ok"}]
    b = chat_to_run(blocks, "run-3")
    assert [(s.action, s.observation, s.thought) for s in b.steps] == [(LS, "a.py", "Listing."), ("submit", "ok", "")]
    # file forms: JSONL of records, a JSON file holding one bare message list
    p = tmp_path / "logs.jsonl"
    p.write_text(json.dumps({"run_id": "a", "task_id": "t", "outcome": 0, "messages": CHAT, "agent": "v1"}) + "\n" +
                 json.dumps(CHAT) + "\n")
    runs = read_chat(p)
    assert [(x.id, task_id(x), x.meta.get("agent")) for x in runs] == [("a", "t", "v1"),
                                                                        ("logs.jsonl:2", task_id(r), None)]
    q = tmp_path / "one.json"
    q.write_text(json.dumps(CHAT))
    assert [len(x.steps) for x in read_chat(q)] == [2]


# ------------------------------------------------------------------------------------------------------------- ATIF
ATIF = {
    "schema_version": "ATIF-v1.2", "session_id": "s1", "agent": {"name": "my-agent", "version": "0.3"},
    "steps": [
        {"step_id": 1, "source": "system", "message": "You are a coding agent."},
        {"step_id": 2, "source": "user", "message": [{"type": "text", "text": "Fix bug 7"}]},
        {"step_id": 3, "source": "agent", "message": "Let me look.", "reasoning_content": "Start with ls.",
         "timestamp": "2026-01-01T00:00:00Z",
         "tool_calls": [{"tool_call_id": "c1", "function_name": "bash", "arguments": {"command": "ls"}},
                        {"tool_call_id": "c2", "function_name": "read_file", "arguments": {"path": "a.py"}}],
         "observation": {"results": [{"source_call_id": "c2", "content": "x = 1"},
                                     {"source_call_id": "c1", "content": [{"type": "text", "text": "a.py"}]}]}},
        {"step_id": 4, "source": "agent", "message": "Run tests.",
         "tool_calls": [{"tool_call_id": "c3", "function_name": "bash", "arguments": "{\"command\": \"pytest\"}"}],
         "observation": {"results": [{"source_call_id": "c3", "content": "", "extra": {"is_error": True}}]}},
        {"step_id": 5, "source": "agent", "message": "Fixed it."},
    ],
    "extra": {"resolved": True},
}


def test_atif_mapping(tmp_path):
    r = atif_to_run(ATIF, outcome_field="extra.resolved")
    assert [(s.action, s.observation) for s in r.steps] == [
        (LS, "a.py"), ('read_file {"path": "a.py"}', "x = 1"), ('bash {"command": "pytest"}', "[error]")]
    assert [s.thought for s in r.steps] == ["Start with ls.\n\nLet me look.", "", "Run tests."]
    assert r.steps[0].t == "2026-01-01T00:00:00Z" and r.meta["final_text"] == "Fixed it."
    assert (r.id, r.outcome) == ("s1", 1.0) and task_id(r).startswith("prompt-")
    assert r.meta["task_text"] == "You are a coding agent.\n\nFix bug 7"
    assert task_id(r) == prompt_hash([{"role": "system", "content": "You are a coding agent."},
                                      {"role": "user", "content": "Fix bug 7"}])     # the same id as before 1.4
    assert r.group == task_id(r) + "|my-agent|0.3" and r.meta["agent"] == "my-agent|0.3"
    assert math.isnan(atif_to_run(ATIF).outcome)                     # ATIF itself carries no outcome
    with pytest.raises(ValueError):
        atif_to_run({"schema_version": "other-1", "steps": []})
    second = dict(ATIF, session_id="s2", steps=ATIF["steps"][:2] + ATIF["steps"][3:])
    p = tmp_path / "atif.jsonl"
    p.write_text(json.dumps(ATIF) + "\n" + json.dumps(second) + "\n")
    runs = read_atif(p, outcomes={"s2": 0, "s1": 1})
    assert [(x.id, x.outcome, len(x.steps)) for x in runs] == [("s1", 1.0, 3), ("s2", 0.0, 1)]
    assert task_id(runs[0]) == task_id(runs[1])                     # same system and user steps
