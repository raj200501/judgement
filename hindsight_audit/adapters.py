"""Adapters from common trace formats to runs in the generic format (Trajectory objects; see io.py).

Every adapter writes a tool call as one step whose action is `format_call(tool_name, arguments)`: the tool name, a
space, and the arguments as canonical JSON (sorted keys). Arguments that arrive as a JSON string are parsed first, so
the same call gives the same action string whichever format it came from, and identical steps compare equal when
finding twins and branch points. The observation is the tool's result as text.

- OpenTelemetry GenAI spans (OTLP/JSON trace export), including judgeval's judgment.* span attributes:
  `otel_to_runs`, `read_otel`.
- SWE-rebench leaderboard trajectories (JSON with `events`): `rebench_to_run`, `read_rebench`.
- Chat message lists with tool calls (assistant `tool_calls` + `tool` messages): `chat_to_run`, `read_chat`.
- ATIF (Agent Trajectory Interchange Format) documents: `atif_to_run`, `read_atif`.
"""
import gzip
import hashlib
import json
import os
from collections import OrderedDict

from .io import outcome_value
from .trajectory import Step, Trajectory

__all__ = ["format_call", "content_text", "prompt_hash", "otel_to_runs", "read_otel", "rebench_to_run",
           "read_rebench", "chat_to_run", "read_chat", "atif_to_run", "read_atif", "OTEL_ARG_KEYS",
           "OTEL_RESULT_KEYS", "READERS"]


# ----------------------------------------------------------------------------------------------------- shared helpers
def canonical_json(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str)


def format_call(name, arguments=None):
    """Action string of a tool call: "<name> <arguments as canonical JSON>", or just "<name>" without arguments.

    Arguments given as a JSON string are parsed and re-serialized with sorted keys; a string that is not JSON is kept
    verbatim, and a JSON string literal is unwrapped ("ls" -> `bash ls`)."""
    name = (str(name).strip() if name is not None else "") or "tool"
    if isinstance(arguments, (bytes, bytearray)):
        arguments = arguments.decode("utf-8", "replace")
    if isinstance(arguments, str):
        s = arguments.strip()
        if not s:
            return name
        try:
            arguments = json.loads(s)
        except ValueError:
            return f"{name} {s}"
        if isinstance(arguments, str):
            return f"{name} {arguments}"
    if arguments is None or arguments == {} or arguments == []:
        return name
    return f"{name} {canonical_json(arguments)}"


def content_text(content):
    """Text of a message or result: strings as they are; lists of content parts joined by newlines (a part's `text`,
    else its `content`); None -> ""; anything else as canonical JSON."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, (list, tuple)):
        out = []
        for p in content:
            if isinstance(p, str):
                out.append(p)
            elif isinstance(p, dict) and isinstance(p.get("text"), str):
                out.append(p["text"])
            elif isinstance(p, dict) and isinstance(p.get("content"), (str, list)):
                out.append(content_text(p["content"]))
            else:
                out.append(canonical_json(p))
        return "\n".join(out)
    return canonical_json(content)


def prompt_hash(messages):
    """Task id derived from a prompt: "prompt-" + 12 hex digits of the SHA-1 of the messages' roles and texts.
    Runs started from byte-identical prompts get the same id."""
    norm = [[str(m.get("role", "")), content_text(m.get("content"))] if isinstance(m, dict) else ["", content_text(m)]
            for m in messages]
    return "prompt-" + hashlib.sha1(canonical_json(norm).encode("utf-8")).hexdigest()[:12]


_TEXT_PARTS = ("text", "input_text", "output_text")


def _plain_text(content):
    """The text of message content: a string as it is; of a list of content parts, the text parts joined by newlines
    (parts of type text, input_text or output_text, or without a type, that have a `text`; GenAI parts of type text
    with a `content`). Tool calls, images, thinking and other parts are left out."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, dict):
        content = [content]
    if not isinstance(content, (list, tuple)):
        return str(content)
    out = []
    for p in content:
        if isinstance(p, str):
            out.append(p)
        elif isinstance(p, dict) and p.get("type", "text") in _TEXT_PARTS:
            t = p.get("text") if isinstance(p.get("text"), str) else p.get("content")
            out.append(t if isinstance(t, str) else "")
    return "\n".join(t for t in out if t)


def _message_text(m):
    """The text of one chat message: its GenAI or Google `parts`, else its `content` (see _plain_text)."""
    if not isinstance(m, dict):
        return _plain_text(m)
    return _plain_text(m["parts"] if m.get("parts") is not None else m.get("content"))


def _system_and_user(messages):
    """(system prompt, first user message) of a list of chat messages, as text: the system and developer messages
    before the first user message, and that user message. A bare string counts as a user message."""
    system, user = [], ""
    for m in messages if isinstance(messages, (list, tuple)) else []:
        role = "user" if isinstance(m, str) else str(m.get("role") or "").lower() if isinstance(m, dict) else ""
        if role in ("system", "developer"):
            system.append(_message_text(m))
        elif role == "user":
            user = _message_text(m)
            break
    return "\n\n".join(t for t in system if t), user


def task_text(system, user):
    """meta["task_text"]: the system prompt and the first user message, as the agent was given them, separated by a
    blank line; "" when the trace has neither. render_text shows it under "## Task"."""
    return "\n\n".join(t.strip() for t in (system, user) if t and t.strip())


def _make_run(run_id, task, steps, outcome, group=None, meta=None):
    meta = dict(meta or {})
    meta["task_id"] = str(task)
    return Trajectory(id=str(run_id), group=str(group) if group is not None else str(task), steps=steps,
                      outcome=outcome_value(outcome), meta=meta)


def _read_text(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as fh:
        return fh.read()


def _read_docs(path):
    """(records, whole): the file parsed as one JSON value (whole=True), else as JSONL (one value per line)."""
    s = _read_text(path).strip()
    if not s:
        return [], False
    try:
        return json.loads(s), True
    except ValueError:
        pass
    out = []
    for i, line in enumerate(s.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError as e:
            raise ValueError(f"{path}, line {i}: not valid JSON ({e})") from None
    return out, False


def _records(path):
    """The records of a file holding one JSON object, a list of objects, or one object per line."""
    d, _ = _read_docs(path)
    return d if isinstance(d, list) else [d]


def _paths(paths):
    return [paths] if isinstance(paths, (str, os.PathLike)) else list(paths)


def _get(d, *names):
    for n in names:
        if n in d and d[n] is not None:
            return d[n]
    return None


def _dotted(doc, path):
    """doc["a"]["b"] for path "a.b"; None if any part is missing."""
    cur = doc
    for part in str(path).split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _match_pending(pending, call_id, name=None):
    """Index of the step a result belongs to: the pending call with this id; without an id, the oldest pending call
    (with this tool name, if one is given and matches)."""
    if call_id is not None:
        for pos, (pid, idx, _) in enumerate(pending):
            if pid == call_id:
                del pending[pos]
                return idx
        return None
    if not pending:
        return None
    if name is not None:
        for pos, (_, idx, nm) in enumerate(pending):
            if nm == name:
                del pending[pos]
                return idx
    return pending.pop(0)[1]


# ------------------------------------------------------------------------------------------------ OpenTelemetry GenAI
# Lookup order for tool arguments and results (the first key found wins; each key is looked up on the span's
# attributes, then on its events' attributes). gen_ai.* comes first, then judgeval, OpenInference, OpenLLMetry,
# pydantic-ai, and generic event attribute names.
OTEL_ARG_KEYS = ("gen_ai.tool.call.arguments", "judgment.input", "input.value", "traceloop.entity.input",
                 "tool_arguments", "arguments", "input")
OTEL_RESULT_KEYS = ("gen_ai.tool.call.result", "judgment.output", "output.value", "traceloop.entity.output",
                    "tool_response", "result", "output")
_INFERENCE_OPS = ("chat", "text_completion", "generate_content")


def _any_value(v):
    """Decode an OTLP/JSON AnyValue ({"stringValue": ...}, {"intValue": "3"}, arrays, kvlists); plain values pass."""
    if not isinstance(v, dict):
        return v
    if "stringValue" in v:
        return v["stringValue"]
    if "boolValue" in v:
        b = v["boolValue"]
        return b if isinstance(b, bool) else str(b).lower() == "true"
    if "intValue" in v:
        try:
            return int(v["intValue"])
        except (TypeError, ValueError):
            return v["intValue"]
    if "doubleValue" in v:
        try:
            return float(v["doubleValue"])
        except (TypeError, ValueError):
            return v["doubleValue"]
    if "arrayValue" in v:
        return [_any_value(x) for x in (v["arrayValue"] or {}).get("values", []) or []]
    if "kvlistValue" in v:
        return {kv.get("key"): _any_value(kv.get("value")) for kv in (v["kvlistValue"] or {}).get("values", []) or []
                if isinstance(kv, dict)}
    if "bytesValue" in v:
        return v["bytesValue"]
    return None if not v else v


def _attributes(attrs):
    if isinstance(attrs, dict):
        return {k: _any_value(v) for k, v in attrs.items()}
    out = {}
    for a in attrs or []:
        if isinstance(a, dict) and "key" in a:
            out[a["key"]] = _any_value(a.get("value"))
    return out


def _nanos(v):
    if v is None or v == "":
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        try:
            return int(float(v))
        except (TypeError, ValueError):
            return None


def _iter_spans(doc):
    for rs in _get(doc, "resourceSpans", "resource_spans") or []:
        res = _attributes((rs.get("resource") or {}).get("attributes"))
        for ss in _get(rs, "scopeSpans", "scope_spans", "instrumentationLibrarySpans",
                       "instrumentation_library_spans") or []:
            for sp in ss.get("spans") or []:
                status = sp.get("status") or {}
                yield dict(trace=str(_get(sp, "traceId", "trace_id") or ""),
                           parent=_get(sp, "parentSpanId", "parent_span_id") or "",
                           name=str(sp.get("name") or ""),
                           start=_nanos(_get(sp, "startTimeUnixNano", "start_time_unix_nano")),
                           attrs=_attributes(sp.get("attributes")),
                           events=[_attributes(e.get("attributes")) for e in sp.get("events") or [] if isinstance(e, dict)],
                           error=status.get("code") in (2, "2", "STATUS_CODE_ERROR", "ERROR"),
                           status_message=str(status.get("message") or ""), res=res)


def _is_tool_span(sp):
    a = sp["attrs"]
    op = a.get("gen_ai.operation.name")
    if op == "execute_tool" or str(a.get("judgment.span_kind", "")).lower() == "tool":
        return True
    if str(a.get("openinference.span.kind", "")).upper() == "TOOL" or str(a.get("traceloop.span.kind", "")).lower() == "tool":
        return True
    return op is None and sp["name"].startswith("execute_tool")


def _is_judgeval_llm(sp):
    return str(sp["attrs"].get("judgment.span_kind", "")).lower() == "llm"


def _is_inference_span(sp):
    a = sp["attrs"]
    if _is_judgeval_llm(sp):
        return True
    op = a.get("gen_ai.operation.name")
    if op is not None:
        return op in _INFERENCE_OPS
    return "gen_ai.output.messages" in a or "gen_ai.completion.0.content" in a


def _tool_name(sp):
    v = _get(sp["attrs"], "gen_ai.tool.name", "tool.name", "traceloop.entity.name")
    if v:
        return str(v)
    nm = sp["name"]
    if nm.startswith("execute_tool"):
        nm = nm[len("execute_tool"):].strip()
    return nm or "tool"


def _find(sp, keys):
    """First of `keys` present on the span's attributes, then on its events' attributes (key order first)."""
    for k in keys:
        if sp["attrs"].get(k) is not None:
            return True, sp["attrs"][k]
        for ea in sp["events"]:
            if ea.get(k) is not None:
                return True, ea[k]
    return False, None


def _maybe_json(v):
    if isinstance(v, str):
        try:
            return json.loads(v)
        except ValueError:
            return v
    return v


def _result_text(v):
    """A tool result as text; a JSON-encoded string literal ("\\"a.py\\"") is unwrapped to its content, and a JSON list
    of text blocks ([{"type": "text", "text": ...}], as judgeval's Claude Agent SDK integration records some results)
    is joined into text."""
    if isinstance(v, str) and len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        try:
            u = json.loads(v)
            if isinstance(u, str):
                return u
        except ValueError:
            pass
    if isinstance(v, str) and v.startswith("[") and v.endswith("]"):
        u = _maybe_json(v)
        if isinstance(u, list) and u and all(isinstance(p, dict) and p.get("type") == "text" and
                                             isinstance(p.get("text"), str) for p in u):
            return "\n".join(p["text"] for p in u)
    return content_text(v)


def _completion_text(v):
    """The assistant text of a completion as judgeval records it in gen_ai.completion (judgment.output for its Claude
    Agent SDK integration): plain text (streamed responses, Google), or the response as JSON: an Anthropic message
    (the text blocks of `content`), an OpenAI or Together chat completion (choices[].message.content), an OpenAI
    Responses object (output[].content[].text of its message items), or a list of messages (the assistant ones). Tool
    calls are left out: they are steps of their own. A string whose JSON has none of these shapes is kept as it is."""
    raw, v = v, _maybe_json(v)
    if isinstance(v, list) and any(isinstance(m, dict) and "role" in m for m in v):
        return "\n".join(t for t in (_message_text(m) for m in v
                                     if isinstance(m, dict) and m.get("role", "assistant") == "assistant") if t)
    if isinstance(v, list) and v and all(isinstance(p, dict) and "type" in p for p in v):
        return _plain_text(v)
    if isinstance(v, dict) and isinstance(v.get("choices"), list):
        msgs = [c.get("message") for c in v["choices"] if isinstance(c, dict)]
        return "\n".join(t for t in (_message_text(m) for m in msgs if isinstance(m, dict)) if t)
    if isinstance(v, dict) and isinstance(v.get("output"), list):
        items = [o for o in v["output"] if isinstance(o, dict) and o.get("type", "message") == "message"]
        return "\n".join(t for t in (_plain_text(o.get("content")) for o in items) if t)
    if isinstance(v, dict) and ("content" in v or isinstance(v.get("text"), str)):
        return _plain_text(v["content"]) if "content" in v else v["text"]
    if isinstance(v, str):
        return v
    return "" if raw is None else str(raw)


def _inference_text(sp):
    """The assistant text of an inference span: the text parts of gen_ai.output.messages, else the legacy
    gen_ai.completion.0.content, else gen_ai.completion (judgeval), else, on a judgeval llm span, judgment.output."""
    a = sp["attrs"]
    msgs = _maybe_json(a.get("gen_ai.output.messages"))
    texts = []
    if isinstance(msgs, list):
        for m in msgs:
            if not isinstance(m, dict) or m.get("role", "assistant") != "assistant":
                continue
            for p in m.get("parts") or []:
                if isinstance(p, dict) and p.get("type") == "text" and isinstance(p.get("content"), str):
                    texts.append(p["content"])
            if isinstance(m.get("content"), str):
                texts.append(m["content"])
    elif a.get("gen_ai.completion.0.content"):
        texts.append(str(a["gen_ai.completion.0.content"]))
    elif a.get("gen_ai.completion") is not None:
        texts.append(_completion_text(a["gen_ai.completion"]))
    elif _is_judgeval_llm(sp) and a.get("judgment.output") is not None:
        texts.append(_completion_text(a["judgment.output"]))
    return "\n".join(t for t in texts if t)


def _request_prompt(req):
    """(system prompt, first user message) of a model request as judgeval records it: gen_ai.prompt holds the
    request's keyword arguments as JSON (Anthropic system and messages; OpenAI messages with system or developer
    messages; OpenAI Responses instructions and input; Google contents and config.system_instruction), and its Claude
    Agent SDK integration puts a list of messages in judgment.input."""
    req = _maybe_json(req)
    if isinstance(req, (list, tuple)):
        return _system_and_user(req)
    if isinstance(req, str):
        return "", req
    if not isinstance(req, dict):
        return "", ""
    system = [_plain_text(req[k]) for k in ("system", "instructions") if req.get(k)]
    config = req.get("config")
    if isinstance(config, dict) and config.get("system_instruction"):
        system.append(_message_text(config["system_instruction"]))
    messages = next((req[k] for k in ("messages", "input", "contents", "prompt") if req.get(k) is not None), None)
    if isinstance(messages, str):
        first_system, user = "", messages
    elif isinstance(messages, dict):
        first_system, user = _system_and_user([dict(messages, role=messages.get("role") or "user")])
    else:
        first_system, user = _system_and_user(messages)
    return "\n\n".join(t for t in system + [first_system] if t), user


def _legacy_prompt(a):
    """The legacy gen_ai.prompt.N.role / gen_ai.prompt.N.content attributes as a list of messages, in N order."""
    by_n = {}
    for k, v in a.items():
        parts = k.split(".")
        if len(parts) == 4 and k.startswith("gen_ai.prompt.") and parts[2].isdigit():
            by_n.setdefault(int(parts[2]), {})[parts[3]] = v
    return [by_n[n] for n in sorted(by_n)]


def _inference_prompt(sp):
    """(prompt, task text) of an inference span, or (None, "") when it records no prompt. prompt is the list of
    messages the task id hashes: gen_ai.system_instructions and gen_ai.input.messages, else the legacy
    gen_ai.prompt.* attributes, else the system prompt and first user message of judgeval's gen_ai.prompt (or of
    judgment.input on a judgeval llm span). The task text is that system prompt and first user message (task_text)."""
    a = sp["attrs"]
    keys = [k for k in ("gen_ai.system_instructions", "gen_ai.input.messages") if a.get(k) is not None]
    if keys:
        parts = [_maybe_json(a[k]) for k in keys]
        system = _plain_text(parts[0]) if keys[0] == "gen_ai.system_instructions" else ""
        first_system, user = _system_and_user(parts[-1]) if keys[-1] == "gen_ai.input.messages" else ("", "")
        system = "\n\n".join(t for t in (system, first_system) if t)
        return [{"role": "prompt", "content": parts}], task_text(system, user)
    legacy = sorted((k, v) for k, v in a.items() if k.startswith("gen_ai.prompt."))
    if legacy:
        return [{"role": "prompt", "content": [legacy]}], task_text(*_system_and_user(_legacy_prompt(a)))
    req = a.get("gen_ai.prompt")
    if req is None and _is_judgeval_llm(sp):
        req = a.get("judgment.input")
    if req is None:
        return None, ""
    system, user = _request_prompt(req)
    if not (system or user):
        return [{"role": "prompt", "content": str(req)}], ""
    return [{"role": "system", "content": system}, {"role": "user", "content": user}], task_text(system, user)


def _str_or_empty(v):
    return "" if v is None else str(v)


def _lookup(spans, key):
    """Value of attribute `key`: root spans first, then the other spans (both by start time), then resource attributes."""
    ordered = [s for s in spans if not s["parent"]] + [s for s in spans if s["parent"]]
    for s in ordered:
        if s["attrs"].get(key) is not None:
            return s["attrs"][key]
    for s in spans:
        if s["res"].get(key) is not None:
            return s["res"][key]
    return None


def otel_to_runs(docs, outcome_key=None, task_key=None, group_keys=(), arg_keys=OTEL_ARG_KEYS,
                 result_keys=OTEL_RESULT_KEYS, run_key=None):
    """Runs from OTLP/JSON trace exports that follow the OpenTelemetry GenAI semantic conventions.

    docs: one export object ({"resourceSpans": [...]}) or a list of them. Mapping (missing attributes are tolerated):
    - run_id: the trace id; all spans of one trace form one run. With run_key (for example judgment.session_id, which
      judgeval sets on every request of a session), the value of that attribute, looked up as for outcome_key: the
      traces that share it form one run, their spans ordered by start time. A trace without the attribute stays a run
      of its own.
    - steps: tool-execution spans, ordered by start time. A span is a tool span if gen_ai.operation.name is
      "execute_tool", judgment.span_kind is "tool", openinference.span.kind is "TOOL" or traceloop.span.kind is
      "tool"; without gen_ai.operation.name, also if the span name starts with "execute_tool".
    - action: format_call(tool name, arguments). Tool name: gen_ai.tool.name, else tool.name, else
      traceloop.entity.name, else the span name without its "execute_tool " prefix. Arguments: the first key of
      `arg_keys` found (default OTEL_ARG_KEYS: gen_ai.tool.call.arguments, judgment.input, input.value,
      traceloop.entity.input, tool_arguments, arguments, input), each key looked up on the span's attributes and then
      on its events' attributes, so gen_ai.tool.* wins over judgment.* when both are present.
    - observation: the first key of `result_keys` found the same way (default OTEL_RESULT_KEYS:
      gen_ai.tool.call.result, judgment.output, output.value, traceloop.entity.output, tool_response, result,
      output), as text, with a JSON-encoded string unwrapped; if none is found and the span status is ERROR,
      "[error] <status message>"; else "".
    - t: span start time in seconds since the epoch.
    - text: assistant text of inference spans that start after the previous tool span and before this one. A span
      is an inference span if gen_ai.operation.name is chat, text_completion or generate_content, or judgment.span_kind
      is "llm" (judgeval's model-call spans); without either, if it has gen_ai.output.messages or
      gen_ai.completion.0.content. The text is that of gen_ai.output.messages, else of the legacy
      gen_ai.completion.0.content, else of gen_ai.completion (judgeval: the response as JSON, or plain text when
      streamed; see _completion_text), else, on a judgeval llm span, of judgment.output (its Claude Agent SDK
      integration). Text after the last tool span goes to meta["final_text"].
    - outcome: the attribute named `outcome_key`, looked up on root spans, then other spans, then resource attributes;
      true/false, 1/0 and words such as "success"/"failure" are understood; missing -> NaN.
    - task_id: the attribute named `task_key`, looked up the same way; else a hash of the prompt of the earliest
      inference span that records one (runs started from the same prompt share it): its gen_ai.system_instructions
      and gen_ai.input.messages, else the legacy gen_ai.prompt.* attributes, else the system prompt and first user
      message of judgeval's gen_ai.prompt; else the run id (each run its own task, so no twins or branch points are
      possible).
    - meta["task_text"]: the system prompt and first user message of that prompt (see task_text).
    - group: task_id, joined with "|" to the values of the attributes named in `group_keys` (for example
      service.version; a missing value counts as ""), so that twins and branch points are only matched within one
      agent version.
    """
    if isinstance(docs, dict):
        docs = [docs]
    by_trace = OrderedDict()
    order = 0
    for doc in docs:
        if not isinstance(doc, dict):
            continue
        for sp in _iter_spans(doc):
            sp["order"] = order
            order += 1
            by_trace.setdefault(sp["trace"], []).append(sp)
    if run_key:
        by_run = OrderedDict()
        for trace_id, spans in by_trace.items():
            v = _lookup(spans, run_key)
            by_run.setdefault(trace_id if v is None else str(v), []).extend(spans)
    else:
        by_run = by_trace
    runs = []
    for run_id, spans in by_run.items():
        spans.sort(key=lambda s: (s["start"] if s["start"] is not None else float("inf"), s["order"]))
        steps, pending = [], []
        prompt, text = None, ""
        for sp in spans:
            if _is_tool_span(sp):
                _, args = _find(sp, arg_keys)
                found, res = _find(sp, result_keys)
                obs = _result_text(res) if found else (f"[error] {sp['status_message']}".rstrip() if sp["error"] else "")
                steps.append(Step(format_call(_tool_name(sp), args), obs, "\n\n".join(pending),
                                  sp["start"] / 1e9 if sp["start"] is not None else None))
                pending = []
            elif _is_inference_span(sp):
                if prompt is None:
                    prompt, text = _inference_prompt(sp)
                txt = _inference_text(sp)
                if txt:
                    pending.append(txt)
        meta = {"final_text": "\n\n".join(pending)} if pending else {}
        if text:
            meta["task_text"] = text
        outcome = _lookup(spans, outcome_key) if outcome_key else None
        task = _lookup(spans, task_key) if task_key else None
        if task is None:
            task = prompt_hash(prompt) if prompt else run_id
        group = "|".join([str(task)] + [_str_or_empty(_lookup(spans, k)) for k in group_keys]) if group_keys else task
        runs.append(_make_run(run_id, task, steps, outcome, group, meta))
    return runs


def read_otel(paths, **kw):
    """Runs from OTLP/JSON files: each file holds one export object, a list of them, or one per line (the collector's
    file exporter). Spans of one trace may be spread over several files. Keyword arguments go to otel_to_runs."""
    docs = []
    for p in _paths(paths):
        docs.extend(_records(p))
    return otel_to_runs(docs, **kw)


# ------------------------------------------------------------------------------------- SWE-rebench leaderboard schema
def _rebench_result_text(e):
    c = e.get("content")
    if c is not None:
        return content_text(c)
    if e.get("content_sha256"):
        return f"[content omitted; sha256 {e['content_sha256']}]"
    if e.get("error") is not None:
        return content_text(e.get("error"))
    return ""


def _rebench_task_text(tr, events):
    """The task text of a SWE-rebench trajectory: from the first prompt event that has messages, else from the
    top-level `prompts` list."""
    for e in events:
        if e.get("type") == "prompt" and isinstance(e.get("messages"), list) and e["messages"]:
            return task_text(*_system_and_user(e["messages"]))
    return task_text(*_system_and_user(tr.get("prompts")))


def rebench_to_run(trajectory, resolved=None, agent=None, run_id=None):
    """One SWE-rebench leaderboard trajectory (a dict or its JSON string) -> Trajectory.

    Events are read in `seq` order. Mapping:
    - tool_call -> a step with action format_call(tool, input); its observation is the content of the tool_result
      with the same tool_call_id (a result without an id goes to the oldest unanswered call; a dict content becomes
      canonical JSON; a missing content becomes "[content omitted; sha256 ...]" when a hash is given, else the error).
    - file_change -> a step "file_change <changes>" with the change status as observation; agent_step -> a step with
      the step name as action and its content as observation.
    - assistant_message -> text: messages since the previous step become the next step's text; messages after the
      last step and final_message go to meta["final_text"].
    - run_id: trajectory_id; task_id: instance_id; outcome: evaluation.resolved; meta["agent"]: participant.key;
      group: "<instance_id>|<agent>", so twins and branch points are only matched within one agent configuration.
    - meta["task_text"]: the system prompt and first user message of the first prompt event with messages, else of
      the top-level `prompts` list (see task_text).
    The arguments resolved, agent and run_id are used only when the JSON lacks the corresponding field (for example
    from the parquet columns resolved, agent_config_id and trajectory_id).
    """
    tr = json.loads(trajectory) if isinstance(trajectory, (str, bytes, bytearray)) else trajectory
    events = [e for e in tr.get("events") or [] if isinstance(e, dict)]
    if all(isinstance(e.get("seq"), (int, float)) for e in events):
        events = sorted(events, key=lambda e: e["seq"])
    steps, pending, narr, final = [], [], [], []

    def add(action, observation=""):
        steps.append({"action": action, "observation": observation, "text": "\n\n".join(narr)})
        narr.clear()

    for e in events:
        ty = e.get("type")
        if ty == "assistant_message":
            txt = content_text(e.get("content"))
            if txt:
                narr.append(txt)
        elif ty == "final_message":
            txt = content_text(e.get("content"))
            if txt:
                final.append(txt)
        elif ty == "tool_call":
            add(format_call(e.get("tool"), e.get("input")))
            pending.append((e.get("tool_call_id"), len(steps) - 1, e.get("tool")))
        elif ty == "tool_result":
            j = _match_pending(pending, e.get("tool_call_id"))
            if j is not None:
                steps[j]["observation"] = _rebench_result_text(e)
        elif ty == "file_change":
            add(format_call("file_change", e.get("changes")), content_text(e.get("status")))
        elif ty == "agent_step":
            add(str(e.get("name") or "").strip() or "agent_step", content_text(e.get("content")))
    task = tr.get("instance_id") or "unknown"
    agent_key = (tr.get("participant") or {}).get("key") or agent
    ev = tr.get("evaluation") or {}
    outcome = ev["resolved"] if ev.get("resolved") is not None else resolved
    rid = tr.get("trajectory_id") or run_id or f"{task}#{(tr.get('run') or {}).get('index', '')}"
    meta = {}
    if agent_key:
        meta["agent"] = str(agent_key)
    final_text = "\n\n".join(narr + final)
    if final_text:
        meta["final_text"] = final_text
    text = _rebench_task_text(tr, events)
    if text:
        meta["task_text"] = text
    group = f"{task}|{agent_key}" if agent_key else task
    return _make_run(rid, task, [Step(s["action"], s["observation"], s["text"]) for s in steps], outcome, group, meta)


def read_rebench(paths, limit=None):
    """Runs from SWE-rebench leaderboard files: .parquet (column `trajectory`, plus `resolved`, `agent_config_id` and
    `trajectory_id` when present; needs pyarrow), .jsonl (one trajectory per line) or .json (one trajectory or a list).
    `limit` stops after that many runs."""
    runs = []
    for p in _paths(paths):
        if str(p).endswith(".parquet"):
            try:
                import pyarrow.parquet as pq
            except ImportError:
                raise ImportError("reading .parquet files needs pyarrow: pip install pyarrow") from None
            pf = pq.ParquetFile(p)
            names = set(pf.schema_arrow.names)
            if "trajectory" not in names:
                raise ValueError(f"{p}: no 'trajectory' column")
            cols = ["trajectory"] + [c for c in ("resolved", "agent_config_id", "trajectory_id") if c in names]
            for batch in pf.iter_batches(batch_size=16, columns=cols):
                for row in batch.to_pylist():
                    runs.append(rebench_to_run(row["trajectory"], resolved=row.get("resolved"),
                                               agent=row.get("agent_config_id"), run_id=row.get("trajectory_id")))
                    if limit is not None and len(runs) >= limit:
                        return runs
            continue
        for tr in _records(p):
            runs.append(rebench_to_run(tr))
            if limit is not None and len(runs) >= limit:
                return runs
    return runs


# ------------------------------------------------------------------------------------------------- chat message lists
_RECORD_KEYS = ("messages", "run_id", "task_id", "group", "outcome", "meta")


def chat_to_run(messages, run_id, task_id=None, outcome=None, group=None, meta=None):
    """A chat message list with tool calls -> Trajectory.

    - Each tool call of an assistant message is a step: action format_call(function.name, function.arguments); the
      legacy function_call field and content blocks of type tool_use (name, input) are read the same way.
    - observation: the content of the `tool` message with the matching tool_call_id (a `function` message, or a
      result without an id, goes to the oldest unanswered call), or of a tool_result content block with the matching
      tool_use_id. Content given as a list of parts is joined into text.
    - text: the assistant's text since the previous step goes to the first tool call of the message; assistant text
      after the last step goes to meta["final_text"].
    - task_id: if not given, a hash of the messages before the first assistant message (system and user prompt), so
      runs started from the same prompt share a task. User messages after the run starts are not steps.
    - meta["task_text"]: the system prompt and first user message (see task_text), unless meta already has one.
    """
    steps, pending, narr, prompt = [], [], [], []
    started = False
    for m in messages:
        if not isinstance(m, dict):
            continue
        role, content = m.get("role"), m.get("content")
        if role == "assistant":
            started = True
            calls, texts = [], []
            for c in m.get("tool_calls") or []:
                if isinstance(c, dict):
                    fn = c.get("function") or {}
                    calls.append((c.get("id"), _get(fn, "name") or c.get("name"),
                                  fn["arguments"] if "arguments" in fn else c.get("arguments")))
            if isinstance(m.get("function_call"), dict):
                calls.append((None, m["function_call"].get("name"), m["function_call"].get("arguments")))
            if isinstance(content, list):
                for b in content:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        calls.append((b.get("id"), b.get("name"), b.get("input")))
                    elif isinstance(b, dict) and isinstance(b.get("text"), str):
                        texts.append(b["text"])
                    elif isinstance(b, str):
                        texts.append(b)
                text = "\n".join(texts)
            else:
                text = content_text(content)
            if text:
                narr.append(text)
            for i, (cid, name, args) in enumerate(calls):
                steps.append({"action": format_call(name, args), "observation": "",
                              "text": "\n\n".join(narr) if i == 0 else ""})
                pending.append((cid, len(steps) - 1, name))
            if calls:
                narr = []
        elif role in ("tool", "function"):
            j = _match_pending(pending, m.get("tool_call_id"), m.get("name") if role == "function" else None)
            if j is not None:
                steps[j]["observation"] = content_text(content)
        elif isinstance(content, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
            for b in content:
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    j = _match_pending(pending, b.get("tool_use_id"))
                    if j is not None:
                        steps[j]["observation"] = content_text(b.get("content"))
        elif not started:
            prompt.append(m)
    meta = dict(meta or {})
    if narr:
        meta["final_text"] = "\n\n".join(narr)
    text = task_text(*_system_and_user(prompt))
    if text and not meta.get("task_text"):
        meta["task_text"] = text
    task = task_id if task_id is not None else (prompt_hash(prompt) if prompt else run_id)
    return _make_run(run_id, task, [Step(s["action"], s["observation"], s["text"]) for s in steps], outcome,
                     group, meta)


def _chat_record(rec, default_id):
    if isinstance(rec, list):
        return chat_to_run(rec, default_id)
    if isinstance(rec, dict) and isinstance(rec.get("messages"), list):
        meta = dict(rec.get("meta") or {})
        meta.update({k: v for k, v in rec.items() if k not in _RECORD_KEYS})
        return chat_to_run(rec["messages"], str(rec.get("run_id", default_id)), task_id=rec.get("task_id"),
                           outcome=rec.get("outcome"), group=rec.get("group"), meta=meta)
    raise ValueError("a chat record must be a list of messages or an object with a 'messages' list")


def read_chat(paths):
    """Runs from chat logs. A file is either one JSON value or JSONL. A record is a list of messages, or an object
    {"messages": [...], "run_id": ..., "task_id": ..., "group": ..., "outcome": ..., "meta": {...}} (all but
    messages optional; other keys go to meta). A JSON file may hold one record or a list of records; a list whose
    items all have a "role" is one run. Runs without a run_id are named "<file name>:<record number>"."""
    runs = []
    for p in _paths(paths):
        d, whole = _read_docs(p)
        if whole:
            if isinstance(d, dict) or (isinstance(d, list) and d and all(isinstance(m, dict) and "role" in m for m in d)):
                recs = [d]
            elif isinstance(d, list):
                recs = d
            else:
                raise ValueError(f"{p}: expected a chat record or a list of records")
        else:
            recs = d
        base = os.path.basename(str(p))
        for i, rec in enumerate(recs, 1):
            try:
                runs.append(_chat_record(rec, f"{base}:{i}"))
            except ValueError as e:
                raise ValueError(f"{p}, record {i}: {e}") from None
    return runs


# ------------------------------------------------------------------------------- ATIF (Agent Trajectory Interchange)
def atif_to_run(doc, run_id=None, task_id=None, outcome=None, outcome_field=None, task_field=None):
    """One ATIF document (a dict or its JSON string) -> Trajectory.

    An ATIF document has schema_version (starting "ATIF") and steps; each step has source ("system", "user" or
    "agent"), message (a string or a list of content parts), and optionally reasoning_content, tool_calls
    ([{tool_call_id, function_name, arguments}]), observation ({"results": [{source_call_id, content, extra}]}) and
    timestamp. Mapping:
    - each tool call of an agent step is a step: action format_call(function_name, arguments); observation: the
      content of the observation result whose source_call_id matches (in the same or a later step; a result without
      an id goes to the oldest unanswered call; an empty result with extra.is_error becomes "[error]"); t: the step's
      timestamp.
    - text: reasoning_content and message of the agent steps since the previous tool call, joined; agent text after
      the last tool call goes to meta["final_text"].
    - run_id: the argument, else session_id; outcome: the argument, else the field at the dotted path
      `outcome_field` (for example "extra.resolved"); ATIF itself has no outcome, so without either it is NaN.
    - task_id: the argument, else the field at `task_field`, else a hash of the system and user steps before the
      first agent step (runs started from the same prompt share it); group: task_id joined with the agent's name,
      version and model_name when the document has an `agent` object.
    - meta["task_text"]: the system steps and the first user step before the first agent step (see task_text).
    """
    if isinstance(doc, (str, bytes, bytearray)):
        doc = json.loads(doc)
    if not isinstance(doc, dict) or not isinstance(doc.get("steps"), list):
        raise ValueError("an ATIF document is an object with a 'steps' list")
    sv = doc.get("schema_version")
    if sv is not None and not str(sv).upper().startswith("ATIF"):
        raise ValueError(f"schema_version {sv!r} does not start with 'ATIF'")
    steps, pending, narr, prompt = [], [], [], []
    started = False
    for st in doc["steps"]:
        if not isinstance(st, dict):
            continue
        if st.get("source") == "agent":
            started = True
            text = "\n\n".join(t for t in (content_text(st.get("reasoning_content")), content_text(st.get("message")))
                               if t)
            if text:
                narr.append(text)
            calls = [c for c in st.get("tool_calls") or [] if isinstance(c, dict)]
            for i, c in enumerate(calls):
                steps.append({"action": format_call(c.get("function_name"), c.get("arguments")), "observation": "",
                              "text": "\n\n".join(narr) if i == 0 else "", "t": st.get("timestamp")})
                pending.append((c.get("tool_call_id"), len(steps) - 1, c.get("function_name")))
            if calls:
                narr = []
        elif not started:
            prompt.append({"role": str(st.get("source") or ""), "content": st.get("message")})
        obs = st.get("observation")
        if isinstance(obs, dict):
            for r in obs.get("results") or []:
                if not isinstance(r, dict):
                    continue
                j = _match_pending(pending, r.get("source_call_id"))
                if j is not None:
                    txt = content_text(r.get("content"))
                    if not txt and (r.get("extra") or {}).get("is_error"):
                        txt = "[error]"
                    steps[j]["observation"] = txt
    rid = run_id if run_id is not None else (doc.get("session_id") or "atif-run")
    if outcome is None and outcome_field:
        outcome = _dotted(doc, outcome_field)
    task = task_id if task_id is not None else (_dotted(doc, task_field) if task_field else None)
    if task is None:
        task = prompt_hash(prompt) if prompt else rid
    agent = doc.get("agent") if isinstance(doc.get("agent"), dict) else {}
    agent_parts = [str(agent[k]) for k in ("name", "version", "model_name") if agent.get(k)]
    meta = {}
    if agent_parts:
        meta["agent"] = "|".join(agent_parts)
    if narr:
        meta["final_text"] = "\n\n".join(narr)
    text = task_text(*_system_and_user(prompt))
    if text:
        meta["task_text"] = text
    group = "|".join([str(task)] + agent_parts) if agent_parts else task
    return _make_run(rid, task, [Step(s["action"], s["observation"], s["text"], s["t"]) for s in steps], outcome,
                     group, meta)


def read_atif(paths, outcomes=None, outcome_field=None, task_field=None):
    """Runs from ATIF files: each file holds one document, a list of documents, or one per line. `outcomes` maps
    run_id (session_id) to outcome; `outcome_field` and `task_field` are dotted paths into each document (see
    atif_to_run). Documents without a session_id are named "<file name>:<record number>"."""
    runs = []
    for p in _paths(paths):
        base = os.path.basename(str(p))
        for i, doc in enumerate(_records(p), 1):
            if not isinstance(doc, dict):
                raise ValueError(f"{p}, record {i}: an ATIF document must be a JSON object")
            rid = str(doc.get("session_id") or f"{base}:{i}")
            y = outcomes.get(rid) if outcomes else None
            try:
                runs.append(atif_to_run(doc, run_id=rid, outcome=y, outcome_field=outcome_field, task_field=task_field))
            except ValueError as e:
                raise ValueError(f"{p}, record {i}: {e}") from None
    return runs


READERS = {"otel": read_otel, "rebench": read_rebench, "chat": read_chat, "atif": read_atif}
