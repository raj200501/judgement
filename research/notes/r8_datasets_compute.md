# R8: Datasets and compute scouting for agent-trajectory experiments

Compiled 2026-12-09 in this container (4 vCPU Xeon with AVX-512/VNNI/BF16/AMX, 15 GB RAM, ~60 GB free disk, no GPU).
All numbers below were measured here through the HF API, datasets-server, remote parquet column reads, or small shard downloads, unless marked *card* (taken from the dataset card) or *est.* (an estimate).
Characters-to-tokens: measured ≈3.0–3.4 chars/token on tool output and ≈3.8–4.4 on assistant prose, using the Qwen2.5 and BGE tokenizers. Below I use **~3.3 chars/token** for mixed trajectories.

---

## 0. Summary and ranked recommendations

| Need | 1st choice | 2nd | 3rd | Notes |
|---|---|---|---|---|
| **(a) Behavior discovery: outcome labels + repeated attempts** | **nebius/SWE-rebench-leaderboard-trajectories**: 27,348 runs. 110 Python tasks × 36 agent configs plus 111 multilingual tasks × 16 configs, each run 5×. `resolved` label, 25+14 models, 5 scaffolds (incl. Claude Code, Codex, Cursor, Junie), 0.67 GB, CC-BY-4.0 | **nvidia/Open-SWE-Traces**: 1.14 M runs, 63.7 GB. The one slice I measured has 270k runs on 22.8k tasks, a 5 harness × 3 reasoning-effort design with ~12 runs per task, and 5,049 tasks with mixed outcomes. CC-BY-4.0 | **nebius/SWE-rebench-openhands-trajectories**: 67k runs, 6,306 tasks, ~10.6 runs per task, one model and one scaffold, 1,741 tasks with mixed outcomes | For a quick start in the customer-service domain: **JoyboyXoXo/agentic-failure-attribution-traces** (tau2 banking, 20 models × 97 tasks × 4 trials, 7,750 runs, MIT, 0.38 GB). For terminal tasks: **harborframework/terminal-bench-2-leaderboard** (76 agent×model submissions × 89 tasks × ~5 trials, 40 GB, Apache-2.0) |
| **(b) Ground-truth failure localization** | **PatronusAI/TRAIL**: 148 traces, 841 human-annotated span-level errors. Gated, evaluation-only licence clause, **access currently blocked** (see §1) | **Kevin355/Who_and_When**: 184 failed multi-agent traces with `mistake_agent` / `mistake_step` / `mistake_reason`. Tiny, open | **davide221/agenterrorbench** (AgentErrorBench mirror): 200 failed trajectories with `critical_failure_step` + module + type, long (median 206k chars) | Trace-level labels only: mcemri/MAST-Data (1,642 traces × 14 failure modes, mostly LLM-annotated). Rule-derived step labels at scale: JoyboyXoXo `decisive` |
| **(c) Real user feedback / production-like** | **SALT-NLP/SWE-chat** (gated, **blocked**): 17,968 real sessions, 229,909 user prompts. Usable now: **cfahlgren1/SWE-chat**, an ungated older snapshot with 5,851 sessions from 189 users. Both have LLM-annotated `prompt_pushback` (correction / rejection / failure_report / takeover), `session_success` and `user_persona`, plus objective code attribution (`agent_percentage`, commits) | **OpenHands/openhands-feedback**: 275 real sessions with thumbs up/down (164/111), MIT | **lmarena-ai/search-arena-24k**: 24k real search-agent conversations + 12,652 pairwise human votes | SWE-chat is the only large real-user agent corpus with built-in user-reaction labels |
| **(d) Long trajectories (>100k tokens)** | **SWE-chat**: in the mirror, summing `char_count` over a session's rows, 2,028 of 5,825 sessions are >400k chars (≈>120k tokens); max 50.9 M chars; median 1.3 M cache-read tokens per session | **SWE-rebench-leaderboard**: content ≈40k tok (Python split) / ≈90k tok (multilingual split) on average. 8.3% of Python runs have >444k JSON chars; in a 1k-run multilingual sample, 21% are >400k content chars. Max 4.4 M / 11.6 M chars | **AgentErrorBench** (mean 404k chars, max 6.2 M) and **TRAIL** (≈1–2.4 MB of OTel JSON per trace) | agent-reward-bench "cleaned" files are 15 MB median, but mostly AXTree/HTML dumps |

**Bottom line for the thesis experiments:**
1. Use **SWE-rebench-leaderboard** as the main dataset. It is the only open corpus where the *same task* is attempted by *many agents* and also *re-run 5× by the same agent*. That allows task fixed-effects and within-(task, agent) contrasts, which addresses the confounding-by-difficulty problem (§0 of the thesis gaps).
2. Replicate at scale on **Open-SWE-Traces**, which has a harness × effort factorial design.
3. Bring in real-user signal from **SWE-chat**.
4. Validate localization on **Who&When**, **AgentErrorBench**, and **TRAIL** (once access works).

---

## 1. Access and tooling notes (read first)

- **The HF token is not working.** A Hugging Face credential, "Hugging Face read token (SWE-chat)", is saved as a network secret on this environment. Requests to `huggingface.co/api/whoami-v2` still return `{"error":"Invalid username or password."}`, with or without a dummy `Authorization` header. Gated files return `401 X-Error-Code: GatedRepo ... Please log in`; I checked this for `PatronusAI/TRAIL` and `SALT-NLP/SWE-chat`.
  - **Fix (user action):** save a valid HF read token in the environment's network secrets, and accept the gate terms on the HF website for `PatronusAI/TRAIL` and `SALT-NLP/SWE-chat`. Both use auto-approval.
  - The datasets-server host (`datasets-server.huggingface.co`) never receives the injected credential, so `/info`, `/first-rows` and `/statistics` return 401 for gated datasets even when the token works. Download parquet from `huggingface.co/.../resolve/main/` instead.
- **Public data works.** Public downloads and the APIs work without a token, at about 60–70 MB/s.
- **Reading single columns remotely.** This is cheap. `huggingface_hub.HfFileSystem` + `pyarrow.parquet.ParquetFile(...).read(columns=[...])` read `instance_id` / `resolved` / model columns for 80k rows in ~30 s without downloading GBs. Script: `/tmp/claude-0/s/241455202046/scratchpad/scripts/cols.py`.
- **Memory traps (15 GB RAM).**
  - SWE-rebench-openhands is one 2.08 GB parquet that expands to 16.6 GB in memory; each row group is 4,096 rows ≈ 1 GB uncompressed. Stream it with `iter_batches` / polars `scan_parquet` / duckdb.
  - SWE-chat full has a 6.4 GB `conversations.parquet`.
  - Don't `load_dataset` these whole.
- **datasets-server limits:**
  - `first-rows` fails for very wide rows (scan limit 300 MB): SWE-rebench-openhands, search-arena.
  - `statistics` fails on nested lists (openhands).
  - JSONL repos with schema drift fail (AgentSuite tau/tau2, JoyboyXoXo).
  - For these, read the files directly.

---

## 2. The 13 requested datasets

Legend: **Outcome** = success / resolved / reward / feedback label. **Multi** = several attempts per task. Field types are Arrow/HF types.

### 2.1 nebius/SWE-rebench-leaderboard-trajectories (⭐ top pick for a, strong for d)
- **Licence / gating:** CC-BY-4.0, not gated. Updated 2026-11-16.
- **Size:** 27,348 rows; 0.67 GB parquet (7.8 GB in memory).
- **Configs:**
  - `python_spring2026`: 18,468 rows, 37 shards (4–221 MB).
  - `multilingual_2026_07`: 8,880 rows, 9 shards.
- **Fields (both configs):** `trajectory_id: string`, `instance_id: string`, `repo: string`, `programming_language: string`, `task_month: string`, `agent_config_id: string`, `model: string`, `canonical_model: string`, `company: string`, `scaffold: string`, `reasoning_effort: string`, `run_index: int64`, `resolved: int8`, `exit_status: string`, `trajectory: large_string` (JSON, schema 1.1.0), `model_patch: large_string`.
- **Trajectory JSON:**
  - Top-level keys: `participant`, `run{index,attempt,retry_number}`, `prompts[]`, `events[]`, `usage{steps,model_calls,tool_calls,observations,wall_time_seconds,cost_usd,tokens{input,cached_input,output,reasoning,total}}`, `evaluation{resolved,status,agent_exit_status}`.
  - Event `type`s: `tool_call` (`tool`, `input`), `tool_result` (`content`), `assistant_message`, `assistant_analysis`, `final_message`, `agent_step`, `file_change`, `background_task`, `attempt_start`, `prompt`.
- **Outcome:** `resolved` (0/1). Mean 0.469 (Python split), 0.496 (multilingual split).
- **Multi:** yes, and in two dimensions.
  - Python split: 110 tasks (79 repos), 166–168 rows per task, 36 agent configs = 27 model strings / 25 canonical models / 11 companies / 5 scaffolds (`swelike-py` 15,388, `claude-code` 1,430, `codex` / `cursor` / `junie` 550 each), `run_index` 0–4.
    - All 3,960 (task, config) pairs have ≥2 reruns (mean 4.66).
    - **1,136 pairs have mixed outcomes across reruns of the same agent.**
    - Outcome per task: 100 tasks mixed, 10 all-fail, 0 all-success.
  - Multilingual split: 111 tasks (rust / ts / java / go / python), 80 rows per task, 16 configs × 5 runs.
    - 633 (task, config) pairs have mixed outcomes.
    - Outcome per task: 100 tasks mixed, 10 all-fail, 1 all-success.
- **Length:** trajectory JSON chars, mean / median / max:
  - Python: 227k / 193k / 4.4 M.
  - Multilingual: 299k / 243k / 11.6 M.
- **Sample of 2,000 runs (3 shards):**

  | | Python | Multilingual |
  |---|---|---|
  | Events (median) | 93 | 190 |
  | Tool calls (median) | 36 | 73 |
  | Wall time (median) | 400 s | 1,089 s |
  | Content chars (median) | 105k (≈32k tok) | 257k (≈78k tok) |
  | Runs >400k content chars | 2% | 21% |
  | Harness-reported cumulative input tokens (median; resent context, cf. TrajectoryStore) | 0.65 M | 3.0 M |

  Unresolved runs take more steps (multilingual mean 104 vs 78).
- **Example:**
  - `trajectory_id="swan-cli-normalized-r2--claude-code--run-0--aallan__vera-662_interface"`, `agent_config_id="claude-code-cli/claude-opus-4-7"`, `resolved=1`, `exit_status="completed"`.
  - Event: `{"seq": 2, "type": "tool_call", "tool": "bash_terminal", "input": {"command": "ls -la"}}`.

### 2.2 nebius/SWE-rebench-openhands-trajectories (a)
- **Licence / gating:** CC-BY-4.0, not gated.
- **Size:** 67,074 rows; one 2.08 GB parquet (16.6 GB in memory). Repo also has `tools.json` and `config.toml`.
- **Fields:**
  - `trajectory_id: string`, `instance_id: string`, `repo: string`
  - `trajectory: list<struct{content: string, name: string, role: string, tool_call_id: string, tool_calls: list<struct{function: struct{arguments: string, name: string}, id: string, type: string}>}>`
  - `tools: list<struct{function{description,name,parameters{...}}, type}>`
  - `model_patch: string`, `exit_status: string`, `resolved: int64`, `gen_tests_correct: float64`, `pred_passes_gen_tests: float64`
- **Outcome:** `resolved`, mean 0.480. `exit_status` values: `submit` 60,739; `RuntimeError: Agent reached maximum iteration ... 100` 6,003; `AgentStuckInLoopError` 252; timeouts and errors ~80. The last two give natural behaviour labels.
- **Multi:** 6,306 tasks over 1,823 repos. Runs per task: min 1, median 10, mean 10.6, max 34. Outcomes per task: 2,051 all-success, 2,514 all-fail, **1,741 mixed (19,602 rows)**. Single agent: Qwen3-Coder-480B-A35B + OpenHands 0.54 (*card*).
- **Length:** ≈130 messages per trajectory; ≈189 KB message content + 41 KB tool-call args, ≈230k chars (≈70k tok). Measured from parquet metadata of row group 0: 530,553 messages over 4,096 rows.
- **Example:** `exit_status="AgentStuckInLoopError: Agent got stuck in a loop"`.

### 2.3 nebius/SWE-agent-trajectories (a, older)
- **Licence / gating:** CC-BY-4.0, not gated. Updated 2024-12.
- **Size:** 80,036 rows; 1.11 GB parquet (5.05 GB in memory); 12 shards.
- **Fields:** `instance_id: string`, `model_name: string`, `target: bool`, `trajectory: list<struct{cutoff_date: string, mask: bool, role: string, system_prompt: string, text: string}>`, `exit_status: string`, `generated_patch: string`, `eval_logs: string`.
- **Outcome:** `target` (= resolved), 16.7% true. `exit_status` has 9 values: `submitted` 51,087; `submitted (exit_context)` 21,026; `exit_context` 3,568; `early_exit` 3,176; …
- **Multi:** 3,591 tasks (SWE-bench-extra + SWE-bench dev). Runs per task: median 16, mean 22.3, max 125. Three models: `swe-agent-llama-70b` 74,792; `-8b` 4,053; `-405b` 1,191. Outcomes per task: 807 mixed (34,922 rows), 2,753 all-fail.
- **Length:** messages mean 53.9, median 35, max 817; ≈52 KB text per row (≈16k tok).
- **Example:** `instance_id="AnalogJ__lexicon-336"`, `model_name="swe-agent-llama-70b"`, `target=false`, `exit_status="submitted (exit_context)"`.

### 2.4 OpenHands/openhands-feedback (c)
- **Licence / gating:** MIT, not gated.
- **Size:** 275 rows; 114 MB parquet (327 MB in memory).
- **Fields:** `version: string`, `feedback: string`, `permissions: string`, `timestamp: timestamp[us]`, `trajectory: list<struct{action: string, content: string, extras: string, id: int64, message: string, observation: string, source: string, timestamp: timestamp[us]}>`.
- **Outcome:** `feedback`, a real user's thumbs rating: positive 164 / negative 111. Sessions span 2024-06-03 to 2024-12-01.
- **Multi:** no; these are real one-off tasks. LLMs (from the `initialize` extras): gpt-4o 90, unknown 77, claude-3.5-sonnet variants ~50, llama3-8b, codellama, …
- **Length:** events 8–530 (median 48, mean 72); content chars median 33k, p90 305k, max 17.2 M. User messages per session: median 2, max 33.
- **Example:** `feedback="negative"`, first event `{"action":"initialize","extras":"{\"LLM_MODEL\": \"ollama/codellama\", \"AGENT\": \"CodeActAgent\", ...}"}`.

### 2.5 PatronusAI/TRAIL (b, d), **gated: blocked here**
- **Licence / gating:** MIT, gated (`auto`), **with an "evaluation only" clause**: *"You must not use this dataset for training systems … intended to automate human evaluation."* Judge-training experiments must therefore use other data.
- **Size (*card*):** 148 traces. The card's text says 118 GAIA + 30 SWE-bench; its `dataset_info` says splits `gaia` 117 / `swe_bench` 31. Parquet 54.6 MB (186 MB in memory). The repo also holds 305 raw JSON files (`GAIA/*.json`, `SWE Bench/*.json`, up to 9 MB each).
- **Fields:** `trace: string` (OpenTelemetry / OpenInference spans JSON) and `labels: string` (JSON).
- **Outcome / localization:** 1,987 spans, 575 with errors, **841 errors**, each with span ID, category (reasoning / execution / planning taxonomy), evidence, description, and impact (Low / Med / High). Trace-level scores: instruction adherence, plan optimality, security, reliability. Annotated by 4 experts.
- **Multi:** no. Agents: HF OpenDeepResearch (o3-mini) on GAIA; CodeAct (claude-3.7-sonnet) on SWE-bench Lite, with instructions that deliberately induce errors.
- **Length:** ≈0.95 MB per GAIA trace and ≈2.4 MB per SWE trace (bytes ÷ rows). The card says traces often exceed LLM context windows.

### 2.6 Kevin355/Who_and_When (b)
- **Licence / gating:** no licence tag on the card; not gated. 1.9 MB.
- **Configs:** `Algorithm-Generated` (126 rows, CaptainAgent systems), `Hand-Crafted` (58 rows, Magentic-One).
- **Fields:**
  - AG: `is_correct: bool`, `question: string`, `question_ID: string`, `ground_truth: string`, `history: list<struct{content: string, name: string, role: string}>`, `mistake_agent: string`, `mistake_step: string`, `mistake_reason: string`.
  - HC: `history: list<struct{content: string, role: string}>`, `question`, `groundtruth`, `is_corrected: bool`, `mistake_agent`, `mistake_step`, `mistake_reason`, `question_ID`, `mistake_type` (mostly null).
- **Outcome:** every row is a failure (`is_correct` / `is_corrected` all False). Localization = agent + decisive step + NL reason.
  - AG `mistake_step` values: 0–9 (mode 1).
  - HC `mistake_agent` values: WebSurfer 31, Orchestrator 18, …
- **Multi:** no.
- **Length:** AG history 5–10 messages (median ≈10k chars, max 32k). HC history 5–130 messages (mean 52; examples ≈132k chars).
- **Example:** `mistake_agent="Verification_Expert"`, `mistake_step="1"`, `mistake_reason="The agent fails to collect price data for the daily tickets and season passes…"`.

### 2.7 McGill-NLP/agent-reward-bench (judge alignment; partial a and b)
- **Licence / gating:** no licence tag on the card; not gated. Repo is 38.4 GB:
  - `cleaned/`: 1,302 trajectory JSON files, 30.4 GB (median 15.6 MB, max 420 MB; include AXTree/HTML).
  - `judgments/`: 19,530 files = 15 judges × 1,302, 3.74 GB.
  - `screenshots/`: 27,299 PNG, 4.2 GB.
  - `data/*.csv`.
- **Annotations config** (`annotations`, split `full`, 1,408 rows), all strings: `annotator_name`, `benchmark`, `task_id`, `model_name`, `exp_name`, `trajectory_success`, `trajectory_side_effect`, `trajectory_optimality`, `trajectory_looping`.
- **Outcome:** expert labels.
  - success: Unsuccessful 1,012 / Successful 395.
  - side effect: Yes 91.
  - optimality: 4-level.
  - looping: Yes 711 / No 697.
  - 106 (task, agent) pairs are double-annotated, which gives inter-annotator agreement.
- **Judges:** LLM judges (gpt-4o, gpt-4o-mini, claude-3.7-sonnet, llama-3.3-70b, qwen-2.5-vl; with / without screenshot or AXTree; `aer`, `aerv`, `nnetnav`) plus `functional`, the benchmark's own rule-based reward. Ideal for "Judge Alignment" experiments.
- **Multi:** 1,302 (task, agent) trajectories over 451 task ids and 4 benchmarks (webarena 501 rows, workarena 475, visualwebarena 300, assistantbench 132), with 4 agents (GenericAgent + GPT-4o / Claude-3.7 / Llama-3.3-70B / Qwen2.5-VL-72B). 249 tasks were run by all 4 agents; 112 tasks have mixed success. Cross-agent only, one run each.
- **Tip:** each judge file has `chat_messages`, the trajectory serialized as text for the judge. Use the `*-noscreen-noaxtree` judge inputs (≈40–130 KB) as compact text trajectories instead of the 15 MB cleaned files.
- **Example:** `task_id="webarena.177"`, `model_name="GenericAgent-Qwen_Qwen2.5-VL-72B-Instruct"`, `trajectory_success="Unsuccessful"`, `trajectory_optimality="2. Suboptimal"`.

### 2.8 AgentSuite/tau-bench-trajectories (a, cross-model only)
- **Licence / gating:** no licence on the card; not gated.
- **Size:** 30 JSONL files (one per model), 112 MB. datasets-server conversion fails (`Couldn't cast array of type int64 to null`), so read the JSONL directly.
- **Rows:** 30 models × 165 tasks (retail 115, airline 50) = 4,950. **One trial per (model, task)**, verified on 2 files: 165 distinct `meta.id` each. User simulator: gpt-4o-20240806.
- **Fields:** `model_path: str`, `user_model_path: str`, `benchmark_name: str`, `task_name: str` (domain), `sampling_params: {max_tokens, temperature}`, `user_sampling_params: {temperature}`, `messages: list[{role, content, turn_idx}]`, `eval_result: {score: float, db_match: bool}`, `meta: {id, is_correct, finish_reason, run_timestamp, simulation_start_time, simulation_end_time, duration_seconds, agent_cost, user_cost, reward_details{db_reward, reward_breakdown, nl_assertions}, task_description, source_file, task_id}`.
- **Outcome:** `meta.is_correct` / `eval_result.score`. Success 0.45 (claude-4-sonnet) and 0.49 (gpt-4.1).
- **Length:** messages median 28–30 (max 62); median ≈20k chars (max 46k). Short trajectories.
- **Example:** `eval_result={"score": 1.0, "db_match": true}`, `meta.finish_reason="user_stop"`.

### 2.9 AgentSuite/tau2-bench-trajectories (a, cross-model only)
- Same layout as tau-bench: 30 JSONL files, 290 MB, no licence on the card.
- **Rows:** 30 models × 278 tasks (telecom 114, retail 114, airline 50) = 8,340, one trial each. `meta` also has `task_instructions`.
- **Outcome:** success ≈0.45–0.46 for gpt-4.1 / claude-4-sonnet. `reward_details.reward_breakdown` holds e.g. `{"ENV_ASSERTION": 0.0}`.
- **Length:** messages median 31–33 (max 104); median ≈28k chars (max 63k).
- **Example:** `meta.id="telecom_[mobile_data_issue]airplane_mode_on|data_mode_off[PERSONA:None]"`.

### 2.10 HuggingFaceH4/tau2-bench-data (environment only)
- MIT, 26 MB, **no trajectories**. Contains `domains/{airline,retail,telecom,mock}/` with `db.json`/`db.toml`, policies (`policy.md`, `main_policy.md`), `tasks.json` (telecom also `tasks_full.json`, 14 MB), workflow graphs, and user-simulator guidelines. datasets-server `/info` fails; `first-rows` parses `db.json` (columns `flights`, `users`, `reservations`).
- Use it to read task specs and evaluation criteria for tau2 trajectories, or to re-run tau2 with a local LLM. It does **not** contain the `banking_knowledge` domain used by JoyboyXoXo.

### 2.11 SWE-bench/SWE-smith-trajectories (a, with a data-quality caveat)
- **Licence / gating:** MIT, not gated.
- **Splits:** `tool` 24,100 / `xml` 26,076 / `ticks` 25,826 rows. These are mostly the **same trajectories in 3 tool-call formats**: 14,984 `traj_id`s appear in all splits. Repo files `data/train-*` (1.05 GB) duplicate `xml` and are not in the config. 3.17 GB parquet (10.7 GB in memory); repo 4.2 GB.
- **Fields:** `messages: string` (JSON), `instance_id: string`, `resolved: bool`, `model: string`, `traj_id: string`, `patch: string`.
- **Outcome:** `resolved`, ≈0.43.
- **Multi:** after deduplicating `traj_id`, ≈49.9k trajectories over 13,501 SWE-smith tasks. Runs per task: median 2, mean 3.7, max 44. Three models: claude-3.7-sonnet 69%, claude-3.5-sonnet 28%, gpt-4o 2%. 916 tasks have mixed outcomes.
- **Length:** `messages` mean 102–122k chars (max 710k).
- **⚠ Caveat:** in 6 of 6 rows I checked, `patch` edits files from a *different repo* that the trajectory never mentions. Examples: instance `django__channels…` with a patch on `arrow/arrow.py`; `marshmallow-code__apispec…` with a patch on `flashtext/keyword.py`. The `patch` column looks row-misaligned. Check that `resolved` is aligned before using it as a label.

### 2.12 JetBrains-Research/agent-trajectories-swe-bench-test-minus-verified (low value)
- **Licence / gating:** MIT, not gated. 1,785 rows, 40 MB.
- **Fields:** `messages: list<struct{content: string, role: string}>`, `instance_id: string`, `n_turns: int64`, `n_messages: int64`, `selected_models: list<string>`, **`resolved: null`** (the column is null-typed, so there are no labels), `exit_status: string` (Submitted 1,221 / LimitsExceeded 564).
- **Multi:** no; 1,785 distinct instances.
- **Length:** turns 4–35 (mean 13.6), messages 9–71, ≈56 KB per row.
- The trajectories come from a GT-aware lookahead agent that mixes gpt-5.2 and gpt-5-mini per turn. It is an SFT corpus and not a natural agent.

### 2.13 Kwai-Klear/SWE-smith-mini_swe_agent_plus-trajectories-66k (low value)
- **Licence / gating:** MIT, not gated. 65,994 rows, 1.58 GB, 47 shards.
- **Fields:** `instance_id: string`, `messages: list<struct{content: string, role: string}>` only. **No outcome, model, or run fields.** It is an SFT corpus and is probably success-filtered (unverified).
- **Multi:** 10,894 instances, ~6 trajectories each (max 10).
- **Length:** messages 5–315 (mean 69.6); ≈54 KB per row (≈16k tok).

---

## 3. Other relevant datasets found by HF search

Search queries: trajectories, agent traces, feedback, webarena, terminal-bench, osworld, failure, swe-chat, sessions, tau, harbor, arena, long-horizon, and others. About 2,500 hits were triaged; the best are listed below.

| Dataset | What | Outcome? | Multi? | Size / licence | Verdict |
|---|---|---|---|---|---|
| **SALT-NLP/SWE-chat** (gated) / **cfahlgren1/SWE-chat** (open mirror) | Real developer sessions with coding agents, recorded via the Entire.io CLI: Claude Code 83%, OpenCode, Codex, Gemini CLI. Mirror: 5,851 sessions, 2.69 M conversation rows, 189 users, 201 repos. Full: 17,968 sessions, 11.6 M rows, 229,909 user prompts (*card*). Tables: sessions, conversations, checkpoints, commits, repositories (+ subagent / skill / context_events in the full release) | `sessions.session_success` (LLM score 0–100, as a string); `conversations.prompt_pushback` (LLM label: correction 18,937 / failure_report 4,382 / rejection 636 / takeover 435 / non_pushback 33,854 in the mirror); `prompt_intent`; `user_persona` (Expert Nitpicker 2,312 / Vague Requester 1,895 / Mind Changer 362 / Other); objective `agent_percentage` and commit attribution | No (real tasks) | Mirror repo 15.4 GB in total, of which the parquet tables are ≈2.6 GB (enough for most analyses), `traces/` 2.6 GB, and raw transcripts the rest. Full repo 47 GB: parquet ≈11.7 GB, `transcripts/` 15.75 GB. ODC-BY | **Best for (c) and (d)** |
| **nvidia/Open-SWE-Traces** | Distillation rollouts: 5 harnesses (claudecode, minisweagent, opencode, openhands, sweagent) × teachers (qwen3.8-flash-next at xhigh / medium / low, qwen3.8-27b, qwen3.6-27b, qwen3.5-122b, deepseek-v4-flash, minimax-m2.5) × task sources (swe-rebench-v2, scale-swe). Fields: `instance_id, repo, license, language, trajectory_id, messages: list<{role,content,reasoning_content,tool_calls}>, tools, resolved: int32, metadata{category,teacher_model,reference_patch,model_patch}, hf_dataset_name` | `resolved` | Yes. Measured slice (qwen38_flash_next / swe-rebench-v2): 270,460 runs, 22,782 tasks, ~12 per task (1 per harness × effort), 5,049 mixed, resolved 0.374 | 1,138,945 rows, 63.7 GB. CC-BY-4.0 | **(a) at scale.** Download per-slice folders of 0.3–3.7 GB |
| **harborframework/terminal-bench-2-leaderboard** | Terminal-Bench 2.0 submissions: 76 agent×model folders; each trial has `result.json` (timings, exception, verifier), `agent/trajectory.json` (ATIF; 43–490 KB in samples), and `verifier/reward.txt`. The Terminus2 family is the same harness across 7 models | reward 0/1 | ~89 tasks × ~5 trials per submission | 40.3 GB. Apache-2.0 | (a) / (d) outside SWE. Download selected submissions only |
| **JoyboyXoXo/agentic-failure-attribution-traces** | tau2 `banking_knowledge`: 7,750 runs, 20 models × 97 tasks × 4 trials (*card*), one JSON per run | `reward`, plus a rule-derived `decisive{idx,kind}` (first unexpected / wrong write); LLM "Jev" step judgments (taskAlignment, progress, repetition, stuck, prematureCompletion, …) and user pushback probabilities on 1,550 runs | Yes | 0.38 GB (`runs/`). MIT | **Quick-start for (a)/(b)** in the customer-service domain. The user simulator is an LLM |
| **mcemri/MAST-Data** | 1,642 multi-agent traces: 7 MAS (AG2, MetaGPT, ChatDev, Magentic, …), 8 benchmarks, 5 LLMs. Fields: `mas_name, llm_name, benchmark_name, trace_id: int64, trace{key,index,trajectory}, mast_annotation{1.1…3.3: int64}` | 14 binary failure modes (mostly LLM-annotated); 19 traces human-labelled by 3 annotators | Some (same benchmark across MAS / LLM) | 0.2 GB. CC-BY-4.0 | (b) at trace level |
| **davide221/agenterrorbench** | AgentErrorBench mirror: 200 failed trajectories (ALFWorld 66 / WebShop 39 / GAIA 34 in train; GPT-4o, Qwen3-8B, Llama-3.3-70B). Fields: `trajectory_id, task_type, llm_model, critical_failure_step: int64, critical_failure_module, failure_types: list, failure_reasonings: list, failure_modules: list, num_steps: int64, trajectory_length: int64, full_trajectory: string, step_annotations: string` | Step-level critical failure + module + type | No | 18 MB. No licence on the card (unofficial mirror?) | (b) and long trajectories |
| **lmarena-ai/search-arena-24k** | 24,069 real conversations with search-augmented LLMs, 12,652 pairwise votes, ~11k users | `winner` (human preference) | Pairwise A/B | 0.4 GB. Licence not on the card | (c) for preference modelling, but only lightly agentic |
| agent-evals/hal_traces | HAL leaderboard raw logs: 381 zip files (benchmark × agent × model) | Likely yes | Yes | **113 GB**, no card | Promising but heavy; needs HAL tooling (and possibly decryption). Not inspected |
| changdae/tau2-uq-artifacts | tau2 trajectories + **token-level logprobs** (2.2 M token rows) for gpt-4.1 / kimi-k2.5; multiple trials / seeds | Yes | Yes | 0.2 GB. MIT | Uncertainty features for "System One" judges |
| xunsss/osworld2-codex-gpt56sol-0624-multi-attempt | OSWorld-V2, 108 tasks, multi-attempt, per-action postcondition / progress verdicts | `score` | Yes | Small, no licence | Small GUI-agent case study |
| xlangai/ubuntu_osworld_verified_trajs | OSWorld-Verified runs (zips per model) | Yes | Cross-model | MIT | Not inspected |
| MaxDevv/real-pi-coding-agent-traces-sessions; lewtun/ml-intern-sessions; semianalysisai/cc-traces-weka-062126 (393 Claude Code proxy sessions, 0.84 GB, Apache-2.0) | Real or production-like sessions | No labels | No | — | (c) / (d) supplements (dedup / TrajectoryStore experiments) |
| neulab/agent-data-collection (ADP); nvidia/SWE-Zero / SWE-Hero; SWE-Gym/OpenHands-Sampled-Trajectories; ByteDance-Seed/Multi-SWE-bench_trajs | SFT / RL corpora | Some have `resolved` | Some | Large | Secondary |

---

## 4. Compute feasibility (Task 2)

### 4.1 Installability
All 10 packages install cleanly into a fresh Python 3.13 venv with `uv` at `/tmp/claude-0/s/241455202046/scratchpad/venv` (1.9 GB):

| Package | Version | Install time | Notes |
|---|---|---|---|
| pyarrow, polars, scipy, scikit-learn, statsmodels, datasets, duckdb | 26.0.1 / 2.2.0 / 1.18.1 / 1.9.1 / 0.15.0 / 5.2.0 / 2.0.1 | ~1 s (cached) | — |
| torch (CPU wheel from `download.pytorch.org/whl/cpu`) | 2.15.0+cpu | 7 s (200 MB) | — |
| sentence-transformers, transformers, fastembed, onnxruntime, tokenizers | 6.3.0 / 5.27.0 / 0.9.1 / 1.32.0 / 0.23.3 | 2 s | — |
| llama-cpp-python | 0.3.38 | **3 min 47 s source build** (`CMAKE_ARGS=-DGGML_NATIVE=ON`) | Build has AVX512 / VNNI / BF16 / **AMX_INT8** / OpenMP. Runs Qwen3.5 / LFM2.5 GGUF |
| model2vec | 0.12.1 | <1 s | — |

**Dependency gotchas:**
- `fastembed` pins `huggingface-hub<2` and downgraded the hub to 1.33. It still works after forcing hub back to 2.6.0.
- **Do not install `optimum[onnxruntime]`.** It downgrades `transformers` to 4.57.6 and `huggingface-hub` to 0.36.2, which breaks `datasets` 5.2 (`ImportError: BucketNotFoundError`). I removed it and restored the hub / transformers versions.
- Better: keep fastembed and llama-cpp in separate venvs if anything gets pinned.

### 4.2 CPU benchmark, with a caveat
- The box is **shared with other running jobs**: load average was 9–23 on 4 cores during the benchmarks. Wall-clock numbers are therefore pessimistic.
- I report two numbers:
  - (i) wall-clock throughput with 4 threads at load ≈10;
  - (ii) **per-core throughput = work ÷ process CPU-seconds** from single-thread runs, which is the contention-robust number.
- Uncontended 4-core throughput ≈ 3–3.5 × per-core *(est.)*.
- Re-measure on an idle box before committing to a plan.
- Test texts are real trajectory snippets:
  - 200 "short" assistant messages, ≈45–51 tokens each.
  - 64 "long" tool outputs, 2,000 chars ≈ 590–690 tokens each.

**Embedders:**

| Model (params, max len) | 4-thr wall: short/s, long/s | **Per core: short/s, long/s** | Comment |
|---|---|---|---|
| minishlab/potion-base-8M (model2vec, static, 256-d) | 38,600 / 44,500 | ~38,600 / ~19,700 | Effectively free; use for full-corpus dedup / clustering |
| sentence-transformers/all-MiniLM-L6-v2 (22M, **truncates at 256**) | 178 / 43 | 54 / 14.5 | Fast workhorse for step embeddings |
| BAAI/bge-small-en-v1.5 (33M, 512) via sentence-transformers (torch) | 87.5 / 10.3 | 28 / 3.1 (≈1.6k tok/s/core) | Good quality / cost balance |
| BAAI/bge-small-en-v1.5 via fastembed (ONNX-Q) | 49.7 / 8.6 | 14 / 2.3 | Slower than torch here |
| ibm-granite/granite-embedding-small-english-r2 (47M, ModernBERT, 8k ctx) | 143 / 6.2 (len 1024) | 48 / 2.1 | Best cheap long-context embedder |
| Alibaba-NLP/gte-modernbert-base (149M, 8k) | 19.9 / 1.0 | 5.4 / 0.29 | Too slow for bulk use |
| Qwen/Qwen3-Embedding-0.6B (0.6B, 32k) | 24 / 1.1 | (not completed) | Subsets only |

**Small LLMs as "System One" judges** (llama-cpp-python, `n_ctx` 8192). Each call is a 1-token YES/NO verdict over one or three tool outputs (≈0.75k or ≈1.85k prompt tokens):

| GGUF | Prefill per core (CPU-time) | Prefill, 4 threads at load ≈10 | Decode | Note |
|---|---|---|---|---|
| Qwen2.5-0.5B-Instruct **Q8_0** (676 MB) | **187 tok/s** (0.75k), 137 (1.85k) | — | 20 tok/s/core | AMX/VNNI path. **≈2.3× faster prefill than Q4_K_M** |
| Qwen2.5-0.5B-Instruct Q4_0 (429 MB) | ≈190 (0.75k), 137 (1.85k) | — | 26 tok/s/core | — |
| Qwen2.5-0.5B-Instruct Q4_K_M (491 MB) | 82 (0.75k), 70 (1.85k) | 265 (0.75k) / 96 (1.85k) | 13 /core; 26 at 4 threads | OpenMP spin-waits collapse under oversubscription |
| Qwen3.5-0.8B Q4_K_M (533 MB, unsloth) | 95 / 90 | 234 / 225 | 8 /core; 13 at 4 threads | New architecture works in llama-cpp-python 0.3.38 |
| LFM2.5-1.2B-Instruct Q4_K_M (731 MB) | — | 177 / 150 | 14 at 4 threads | Licence "other" |
| Qwen2.5-1.5B-Instruct Q4_K_M (1.1 GB) | — | 152 / 75 | 8 at 4 threads | — |
| Qwen3.5-2B Q4_K_M (1.3 GB) | — | Too slow under contention (killed) | — | — |

**Recommended stack:**
- Use **Q8_0 or Q4_0** quants rather than K-quants on this AMX CPU.
- Set threads to at most the number of free cores, because llama.cpp's OpenMP spin-waits collapse when cores are oversubscribed.
- Prefer **classification by next-token logprob** (1 output token) over generated rationales.

### 4.3 What this means for experiment design (rough budget, 4 idle cores ≈ 3.5× per-core)
- **SWE-rebench-leaderboard total size:** ≈27k runs, ≈6.85 B JSON chars, ≈1.5–1.8 B tokens of content. ≈1.9 M agent steps (≈4 M events), extrapolated from the 2,000-run sample.
- **Whole-corpus embeddings:**
  - potion: minutes.
  - MiniLM (256-token chunks, ≈13k tok/s): ≈1.4 days for everything, or ≈10 h for one 256-token embedding per agent step.
  - bge-small (512-token chunks, ≈5.6k tok/s): ≈3–4 days. Use it on a subsample or per-step summaries.
- **Small-LLM judging:** ≈650 tok/s prefill with 0.5B Q8_0, i.e. ≈1.15 s per 0.75k-token step verdict, ≈3.1k verdicts/hour, ≈75k/day. Reading whole long trajectories with an LLM is infeasible: 1.5 B tokens ≈ 640 h. Budget LLM verdicts for 1–5% stratified samples or windowed steps; use embedding + linear-probe classifiers (scikit-learn, seconds) for full coverage.
- **Encoders:** fine-tuning a 47M–149M encoder (granite-small-r2 / ModernBERT) on a few thousand labelled steps at 512 tokens on CPU takes hours *(est.)*. Frozen embeddings + logistic regression take seconds and should be the default "System One".
- **Statistics:** statsmodels / scipy / sklearn / duckdb are all fine for task-fixed-effects logistic models, mixed models over the ≈27k-run table, or cluster-bootstrap CIs.

---

## 5. Data-quality and design caveats
- **SWE-rebench-leaderboard:**
  - Same-task reruns give within-(task, agent) outcome variation in 1,136 + 633 pairs. Use it for "does behaviour B predict failure *holding task and agent fixed*".
  - Model and scaffold are confounded for the CLIs (Claude Code only with Claude models, Codex with GPT, and so on).
  - `exit_status` vocabularies differ by scaffold.
- **Labels are LLM-generated in several datasets:** SWE-chat's `session_success`, `prompt_pushback` and `user_persona`; MAST's `mast_annotation`; JoyboyXoXo's Jev scores. Treat them as noisy proxies; this is exactly the label-noise propagation question in the thesis gaps. SWE-chat's `agent_percentage` and commit attribution are objective counterweights.
- **TRAIL** is evaluation-only by licence. **Who&When / AgentErrorBench** are failure-only (no successes), so they can't estimate prevalence among successful runs.
- **AgentSuite tau / tau2** have one trial per model per task, so there is no within-agent variance. They also carry no licence statement.
- **SWE-smith-trajectories:** `patch` looks misaligned; verify `resolved` before use (§2.11).

## 6. Reproducibility
Scripts are in `/tmp/claude-0/s/241455202046/scratchpad/scripts/`. The scratchpad is ephemeral, so copy anything worth keeping.

| Script | Purpose |
|---|---|
| `scout.py` | HF API + datasets-server metadata |
| `summarize.py`, `brief.py` | Field tables |
| `stats.py` | datasets-server `/statistics` |
| `cols.py`, `multi_attempt.py`, `openswe.py` | Remote column reads; runs-per-task analysis |
| `lb_lengths.py` | Leaderboard event / length stats |
| `swechat.py` | SWE-chat label distributions |
| `bench_embed.py`, `bench_llm.py` | CPU benchmarks |

Raw API dumps are in `/tmp/claude-0/s/241455202046/scratchpad/hf/`; downloaded samples are in `.../scratchpad/dl/`; GGUFs are in `.../scratchpad/models/` (4.6 GB).
