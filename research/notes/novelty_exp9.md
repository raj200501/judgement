# Novelty check: Experiment 9 (frontier-agent traces: outcome swap, dashboard illusion, outcome illegibility)

The search was run on 2026-12-23 and covers arXiv through 2612.xxxxx plus non-arXiv web sources.

The study under check: public SWE-rebench leaderboard traces of Claude Code, Codex, Cursor and frontier models in a SWE-agent-style harness, judged by Claude Haiku and Claude Opus.

## How the evidence was verified

**arXiv papers.**
- Each paper cited below was opened at `arxiv.org/abs/<id>`, where I read the title, the submission date and the abstract.
- "Abstract" quotes come from that page.
- Body-text quotes come from the arXiv HTML (`arxiv.org/html/<id>`) or the arXiv PDF via `pdftotext`. None comes from memory or from a search engine's summary.
- Quotes are verbatim. The one place where LaTeX rendering was normalised is paraphrased, not quoted, and marked `[math normalised]`.

**Non-arXiv sources.** Each was opened directly and is flagged as non-arXiv and not peer reviewed:
- two GitHub READMEs, fetched as raw files;
- two blogs;
- one AHRQ PSNet summary of a 1991 JAMA paper.

**Semantic Scholar.** The API returned HTTP 429 on every request; I tried three endpoints, all listed in the query log. OpenAlex was used instead as the scholar-index source.

**Not cited.** I could not open primary pages for classic human outcome-bias work: PubMed and Europe PMC records for Staw 1975, Fischhoff 1975 and the "performance-cue" literature. None of it is cited.

## Verdicts at a glance

| Finding | Verdict | Closest prior work |
|---|---|---|
| F1. Outcome swap: the evaluative score moves, the factual tags hold | **Partly new** | Disclosure moves judge scores: 2611.29354 (+0.103 AUC from verdict disclosure); 2608.22960 (Codex CLI traces, full trace plus outcome vs prefix only). Counterfactual verdict cues: 2611.05662, 2605.23970. Holistic vs granular label sensitivity: 2508.21164. Counter-evidence that categorical judgments are not immune: 2608.25869, 2608.21097 |
| F2. Dashboard illusion | **Partly new (narrow)** | 2611.29354 §6.1; 2608.22960 §3.2 and App. C.9; CatchBench 2608.22808; ReplayRCA 2610.41025; driver sign reversal in 2604.02547; leakage taxonomy in 2207.07048 [L2] |
| F3a. Outcome illegibility under matched pairs | **Partly new (narrow).** The task-difficulty shortcut itself is **not new** | "Persuaded, Not Informed" (non-arXiv; same-instance pairs, judges at chance); 2611.08285; 2610.05572; 2611.29354 App. E (same-task, same-actor pairs, above chance for small actors). Contrary: 2611.23309 |
| F3b. Final-message success claims are uninformative | **Not new as a phenomenon.** The matched-pair discrimination measurement is **partly new** | 2609.20812; 2611.25760; 2606.09863; 2608.27808; FeatureArc 2610.37434 (a green self-test barely predicts hidden F2P, measured within groups). Contrary: the Prolific blog (Opus 5.5 reports were informative) |
| F4. Implication | **Partly new** | Pieces in 2611.29354 §6.1, 2608.22960 §3.2, 2611.08285, 2610.05572 and "Persuaded, Not Informed". Counter: 2611.29354 (an endpoint-blind score is informative for small actors), 2611.23309, 2606.07889 |

---

## Finding 1: Outcome swap on frontier-agent traces

**Verdict: PARTLY NEW.**

**Already known.**
- Telling an LLM judge the terminal verdict makes its process score track that verdict. The closest is 2611.29354: standalone AUC rises by +0.103 when the terminal verdict is disclosed.
- The human-reviewer version of the effect is old (Caplan et al. 1991, below).
- Counterfactual verdict cues are known to flip agent-as-a-judge verdicts, including for Claude judges (2611.05662).

**Not found in any source:**
1. A within-item **swap** for judges of agent traces: the same trace shown once with its true verdict and once with the opposite one. Prior agent-trace work compares true-verdict disclosure against no disclosure, or uses a false note against no note.
2. A same-item contrast where **judge-extracted factual or behavioural tags pass an equivalence test** while the evaluative score moves.
3. Either of the above on **frontier or product coding agents with hidden-test verdicts**.

### Closest prior work

**arXiv 2611.29354.** *Endpoint-Conditioned Process Value: What an Endpoint-Blind Process Score Adds Once Terminal Status and Cost Are Known* (2026; submitted 22 Nov 2026).
- Abstract:
  > "disclosing the terminal verdict inflates its standalone discrimination by +0.103, while reference disclosure and tool-output redaction move it by nothing an interval separates from zero."
- §6.1 "Outcome disclosure inflates value":
  > "What it adds is a re-encoding of the verdict the model can exploit, indistinguishable in an output table from process insight"

  > "A harness that discloses the outcome is not measuring the same quantity as one that does not."
- §3.4 "Process score and evidence firewall" defines the disclosure arm:
  > "terminal : plus the terminal evaluator’s verdict, stated in words."
- Differences from F1:
  - It compares true-verdict disclosure against a firewalled condition. There is no swap.
  - The actors are small open-weight models. §4.2: > "Three open-weight actors spanning 4B, 8B and 14B – Qwen3-4B , Qwen3-8B and Qwen3-14B"
  - The task is regression-test generation. §4.1: > "We use 158 SWE-bench-Verified tasks across 7 Python repositories"
  - The behavioural features are harness counters, not judge-extracted tags. §3.5: > "it hands the baseline every cheap trajectory statistic that does not require a judge"

**arXiv 2608.22960.** *What Process Evaluation of Coding Agents Actually Measures: Action, Task, and Step Are Three Different Levels* (2026; submitted 24 Aug 2026).
- Abstract:
  > "full-trace judges exhibit systematic collider bias, suggesting that current process evaluation often measures semantic relevance rather than certified causal contribution."
- §3.2 "Problem formulation":
  > "Conditioning additionally on later actions or on the terminal outcome changes the estimand and, in the case of full-trace judging, introduces post-treatment bias. This is why process evaluation can appear informative while still failing to provide valid step-level causal attribution."
- App. B.2 "Experimental settings":
  > "Both judge conditions use the same model and the same rubric, and differ only in the visible portion of the trace"

  It goes on: the full-trace condition sees τ1:T and the realized outcome Y, and the prefix-only condition sees a fixed 60% prefix with the outcome withheld `[math normalised]`.
- The agent is a frontier product agent. App. B.2:
  > "Codex CLI driven over its JSON-RPC app-server"

  > "Backing model gpt-5.5-0424-global"
- §4.6:
  > "The verdict moves later in 59 of 70 episodes"
- Differences from F1:
  - The outcome is disclosed together with the later steps, so the outcome is not isolated.
  - The measured quantity is the location of the decisive step, not a quality score or factual tags.
  - The outcome is file-localisation recall, not hidden tests.
- This is the only prior work I found that runs an explicit with-outcome vs without-outcome judge manipulation on traces from a frontier product agent (Codex CLI).

**arXiv 2611.05662.** *Grounded but Not Immune: Confirmation Bias in Agent-as-a-judge* (2026; submitted 3 Nov 2026).
- Abstract:
  > "a single false pre-screening note, attributed to an authority and carrying no evidential bearing on the correct verdict, overturns up to 40% of a tool-using judge's correct verdicts across four judges and five datasets, even though the judge collects decisive evidence"

  > "For the two Claude judges, the failure is predominantly over-trust (67-75% of harmful flips), while smaller judges have error modes spread across all three."
- This is the closest counterfactual-verdict experiment on judges of agent trajectories, and its pattern (evidence collected, verdict overturned) resembles F1. However, it measures only the final verdict: there are no factual tags, no quality score, and no equivalence test.

**arXiv 2605.23970.** *Faithful or Fabricated? A Causal Framework for Rationalization Bias in LLM Judges* (2026; submitted 13 May 2026).
- Abstract:
  > "We introduce a suite of cue interventions (Blind, Truth, Flip, Placebo, Reveal-After)"

  > "we find substantial cue-anchored rationalization under label and placebo perturbations"
- This is the closest true-vs-flipped label design, but it is applied to summary rankings. It does not separate factual items from evaluative ones.

**arXiv 2610.29609.** *Who Verifies the Agent's Success Claim? Self-Report Leakage in GUI-Agent Completion Judging* (2026; submitted 21 Oct 2026).
- Abstract:
  > "the agent's own self-report changes how completion is judged"

  > "The same judge reads the same task and trace; only that self-report is included or withheld."

  > "Withholding it improves trace-only dangerous-misreport recall by 43.4 percentage points with Qwen3.5-35B-A3B"
- The manipulated cue is the agent's claim, not the verdict, and the agents are GUI agents. Its mitigation, "claim-blind trace analysis" with deterministic rules over extracted evidence, is close in spirit to relying on factual tags. It does not test whether extraction is robust to the outcome.

**arXiv 2609.13454.** *Hindsight Bias in Clinical Temporal Reasoning: How Future Data Exposure Affects Large Language Model Judgment* (2026; submitted 11 Sep 2026).
- Abstract:
  > "full timeline exposure produces consistent hindsight-sensitive shifts, while temporal masking reduces bias without lowering accuracy."
- This is clinical QA, not judging agent traces.

**arXiv 2508.21164.** *Quantifying Label-Induced Bias in Large Language Model Self- and Cross-Evaluations* (2025; submitted 28 Aug 2025).
- Abstract:
  > "False attribution frequently reversed preference rankings, producing shifts of up to 50 percentage points in voting outcomes and up to 12 percentage points in quality ratings."
- This partly parallels "holistic judgments move more than granular ones". The cue is authorship, not outcome.

**arXiv 2612.03224.** *Seen but Overruled: Why Multimodal LLM Judges Miss Visual Errors and What Repairs Them* (2026; submitted 2 Dec 2026).
- Abstract:
  > "in most of these the evidence has the right sign but a preference matches or outweighs it"
- This parallels "perception intact, evaluation overruled", in multimodal judging.

**arXiv 2611.07051.** *Trustworthy Evaluation of Deployed LLM Agents: Closing the Loop from Measurement to Release* (2026; submitted 4 Nov 2026).
- Abstract:
  > "rule-derived outcomes agree across models better than direct labels (kappa 0.84 vs. 0.52)"
- Checkable labels beat holistic ones on agreement here, but there is no outcome manipulation.

**Counter-evidence: categorical and factual judgments are not immune to cues in general.**
- **arXiv 2608.25869.** *Anchoring Bias in LLM-as-a-Judge Systems: Prior Scores Compromise Evaluation Independence* (2026; submitted 26 Aug 2026). Abstract:
  > "anchored metadata blocks 48% of error corrections and flips 10.18% of correct judgments toward an assigned wrong label, demonstrating the bias extends beyond numerical scoring to categorical decisions"
- **arXiv 2608.21097.** *When Trust Meets Truth: Trust-Truth Separability in LLM-as-Judge* (2026; submitted 21 Aug 2026). Abstract:
  > "Source attribution shifts not only trust scores but also truth verdicts and logit-derived correct-side probabilities."

**Human-judgment antecedent (non-arXiv).** Caplan RA, Posner KL, Cheney FW. "Effect of outcome on physician judgments of appropriateness of care." *JAMA* 1991;265(15):1957-60. Verified only through the AHRQ PSNet summary (https://psnet.ahrq.gov/issue/effect-outcome-physician-judgments-appropriateness-care), not the article itself. PSNet summary:
> "the care in cases with a severe outcome was approximately 30% more likely to be judged as substandard in comparison with the identical case with a favorable outcome."

This is a matched outcome-swap design on human reviewers. It has no factual items.

### What remains new (conservative)

**(a) The swap design on frontier-agent traces.** Each trace is shown once with its true SWE-rebench hidden-test verdict and once with the opposite verdict, then judged by Claude Haiku and Opus. The traces come from Claude Code, Codex, Cursor and frontier models in a SWE-agent-style harness. The closest prior work differs in actor, outcome or contrast:
- 2611.29354: small open-weight actors, true-verdict disclosure vs none.
- 2608.22960: Codex CLI, but the outcome is shown together with the later steps, and the quantity is decisive-step location.
- 2611.05662: a false note vs no note, with the verdict as the only measured item.

**(b) The pre-registered same-item contrast.** The 1–7 quality score for the first 10 steps moves by +0.32. Four low-inference yes/no tags stay within ±5 pp and pass equivalence tests: ran tests, edited a file, hit an error, repeated a command. I found no prior equivalence result for judge-extracted factual tags under outcome manipulation.

**Scope to state in the write-up:**
- one judge family (two models), four tags, one cue (verdict swap), the first-10-step window;
- 2608.25869 and 2608.21097 show that categorical or factual judgments can move under other cues;
- so the claim is "these tags were robust to this cue", not "factual tags are immune".

---

## Finding 2: Dashboard illusion

**Verdict: PARTLY NEW (narrow).**

**Already published (the ingredients):**
- Outcome disclosure inflates a judge score's discrimination (2611.29354).
- Full-trace judging with the outcome carries post-treatment or collider bias (2608.22960).
- Post-hoc and live performance diverge (CatchBench, ReplayRCA).
- Behavioural "drivers" can reverse sign once a confound is controlled (2604.02547).
- A feature that is a proxy for the outcome is a named leakage class (2207.07048).

**Not found:** the same early-window label computed **with the outcome shown vs as-of** on the same runs and used as a **failure-driver ranking**, where:
- predictive validity disappears without the outcome (AUROC 0.58 → 0.47);
- the label is the top within-pair "driver" with the outcome shown;
- the label's within-pair lift reverses sign as-of.

### Closest prior work

**arXiv 2611.29354** (above). §6.1 "Outcome disclosure inflates value":
> "Its standalone discrimination rises to 0.831, a paired gain of +0.103 ([+0.061, +0.149]) over the firewalled judge on the same units."

Differences from F2:
- This is the discrimination of a process score, not a driver ranking.
- The firewalled score keeps substantial signal for these small actors (Table 4: AUC 0.728).

**arXiv 2608.22960** (above).
- §4.6:
  > "The verdict moves later in 59 of 70 episodes"
- App. C.9 "Additional measurements behind the attribution results":
  > "The collider contrast moves the verdict from a mean normalized position of 0.214 under the prefix-only condition to 0.751 under the full-trace condition, with a median displacement of +0.667."
- This contrasts full trace plus outcome with prefix only, for step attribution. It does not look at predictive validity or failure-driver lift, and the outcome is confounded with the later steps.

**arXiv 2608.22808.** *CatchBench: When Can an Agent Failure Be Caught?* (2026; submitted 24 Aug 2026, v5 12 Dec 2026). Abstract:
> "It scores the same runs live and after they end, and every score sits beside a trivial reader (i.e., a rule or model using at most one surface property)."

> "First, on our SWE-Gym board, run size predicts failures on the finished trace (0.81 ROC-AUC) but not after four steps."

> "Third, few failures are caught early: with alerts calibrated to 5% false alarms on training runs, frontier judges flag at most a third of failed SWE-Gym runs before they end."

**arXiv 2610.41025.** *ReplayRCA: Measuring Post-hoc Diagnosis and Live Oversight of Agent Failures by Counterfactual Replay* (2026; submitted 29 Oct 2026). Abstract:
> "a post-hoc autopsy, where the diagnoser sees the whole failed run and is told that it failed, and live oversight, where a supervisor watches the run unfold and may intervene once, before an irreversible action, without knowing whether the run will fail."

> "the supervisor that is among the best post-hoc diagnosers (GPT-6.1 Sol) is the weakest live one"

> "post-hoc diagnostic performance can be a poor proxy for live oversight."

**arXiv 2604.02547.** *Beyond Resolution Rates: Behavioral Drivers of Coding Agent Success and Failure* (2026; submitted 2 Apr 2026). Abstract:
> "The widely reported correlation between trajectory length and failure reverses direction once task difficulty is controlled, revealing it as a confound."

This is a driver sign reversal caused by task difficulty, not by label provenance.

**arXiv 2610.17633.** *Executable Prefix Values for Locating Agent Failures* (2026; submitted 13 Oct 2026). Abstract:
> "the newest judges flag mistakes in 8/10 and 10/10 successful runs"

> "For 66% of the labels, the agent's success probability does not drop at the labeled step; only 7/188 answers name the decisive step."

**arXiv 2611.05650.** *Attributing Agent Failures to Their History Needs an Executed Counterfactual: Toward a Reporting Standard* (2026; submitted 3 Nov 2026). Abstract:
> "Published explanations of why long-horizon agents fail are commonly taxonomies labeled over completed trajectories: a judge reads a transcript and names the failure."

**arXiv 2610.37434.** *FeatureArc: Benchmarking Coding Agents on Evolving Features* (2026; submitted 27 Oct 2026). §IV-B "Trajectory Analysis":
> "Process labels describe behavior visible in the specifications, trajectory, and agent code; diagnosis labels additionally use hidden-test evidence to explain the observed failure."

This is a design practice that separates outcome-blind labels from outcome-aware ones. The difference between them is not measured.

**arXiv 2612.13673.** *Measuring How AI Agents Persuade and Negotiate: Outcome-Grounded Process Evaluation of Strategic Dialogue* (2026; submitted 8 Dec 2026). Abstract:
> "The behaviors our rubric scores predict success early in the interaction and failure late, an effect that whole-conversation scoring averages away."

This shows a judge score's predictive validity depending on stage, in negotiation. There is no disclosure manipulation.

**Prefix monitors.** These are as-of judges and predictors, but none is a disclosure contrast:
- **arXiv 2610.25525**, *StopLoss: Teaching Agents to Predict Failure and Stop Early* (2026; submitted 18 Oct 2026). Abstract:
  > "Final outcomes label earlier local windows"

  > "StopLoss is compared against six general-purpose judges reading identical windows."
- **arXiv 2608.29685**, *Last Step Matters: Early Uncertainty Cannot Predict Failure in Long-Horizon Agents* (2026; submitted 30 Aug 2026; deep-research tasks). Abstract:
  > "verbal confidence reliably distinguishes failures at trajectory completion, achieving a mean AUROC of 0.85, whereas all evaluated signals offer limited predictive value earlier in execution, with none exceeding a mean AUROC of 0.60 at 50% trajectory progress."

**arXiv 2207.07048.** *Leakage and the Reproducibility Crisis in ML-based Science* (2022; submitted 14 Jul 2022). §2.4 "Towards a solution: A taxonomy of data leakage", item [L2]:
> "If the model has access to features that should not be legitimately available for use in the modeling exercise, this could result in leakage. One instance when this can happen is if a feature is a proxy for the outcome variable (Kaufman et al., 2012)."

### What remains new (conservative)

1. **The provenance contrast on frontier-agent runs.** The same early-window quality label predicts success only when the judge saw the outcome (AUROC 0.58), not as-of (0.47). Its apparent early-warning value is therefore attributable to disclosure.
2. **The consequence for failure-driver analytics.** With the outcome shown, the quality label ranks first by within-pair failure lift. Labelled as-of, its sign reverses. I found sign reversals caused by difficulty control (2604.02547) and live vs post-hoc gaps (CatchBench, ReplayRCA). I did not find a driver-ranking reversal attributable to label provenance.

Do not claim novelty for the general warning that hindsight labels leak the outcome: 2611.29354, 2608.22960 and 2207.07048 [L2] already make it.

---

## Finding 3(a): Outcome illegibility under matched pairs

**Verdict: PARTLY NEW (narrow).**

**Not new:**
- The task-difficulty shortcut in pooled AUROC: 2610.05572, 2611.08285, 2609.03436, 2612.01106.
- Same-instance matched pairs for LLM judges of coding agents. "Persuaded, Not Informed" already uses resolved/unresolved pairs on the same instance and finds judges at chance.
- Same-task, same-actor pairs for an endpoint-blind process score. 2611.29354 App. E has these, but with above-chance results for small actors.

**What remains:**
- pairs matched on **the same agent configuration and the same task**;
- for **frontier and product agents**, with hidden tests as the outcome;
- judged from the **full rendered trace without the verdict** by frontier judges;
- with point estimates below chance: AUROC 0.44, within-pair accuracy 0.40.

### Closest prior work

**"Persuaded, Not Informed: How Trajectories Bias LLM Judges of Coding Agents"** (non-arXiv; an AES Fall 2026 extended abstract plus its code repository).
- The arXiv title search found only an unrelated paper. The title comes from the GitHub page title as shown in search results; the README heading is "How reliable are LLM judges for agent trajectories?".
- Verified by opening `https://raw.githubusercontent.com/kieramccormick/persuaded-not-informed/main/README.md` and `results/summary.md` (generated 2026-11-08). github.com itself was blocked from this session.
- README, "Design in brief" (markdown emphasis kept):
  > "Each pair is one resolved and one unresolved trajectory on the *same* instance, drawn from instances where the six agents disagree."
- README, "Headline result":
  > "all four judges are at chance (balanced accuracy 0.49–0.56). They call 62–97% of failed runs successful, and seeing the trajectory pushes verdicts further toward "success" without improving accuracy."
- Differences from F3a:
  - Pairs are formed across six model submissions within an instance. The submissions come from one mini-SWE-agent v2.0.0 batch, and pairs are drawn from instances "where the six agents disagree". Agent ability can therefore differ inside a pair.
  - All agents use one research scaffold. The judges are DeepSeek-V3.2, Gemma-4-31B, Nemotron-3-Ultra and GPT-5-mini.
  - The metric is a binary verdict's balanced accuracy, not a forecast AUROC.
- This is the closest prior work for F3a.

**arXiv 2611.08285.** *Hard Issue, Weak Model, or Bad Run? Rethinking Failure Prediction for Coding Agents* (2026; submitted 5 Nov 2026). Abstract:
> "The first is issue difficulty: a reference score that never looks at the run, only at how hard the issue is for other models, reaches 0.92 AUROC, whereas trajectory predictors reach about 0.62."

> "The second is model ability: within an issue, knowing which model ran predicts failure better than our predictors do, and the predictors largely reproduce the overall ability ranking of the models."

> "Beyond difficulty and ability, what predictors gain from the trajectory is statistically equivalent to zero."

**arXiv 2610.05572.** *Disentangling Task Difficulty from Run-Level Failure in Agent Failure Prediction* (2026; submitted 4 Oct 2026). Abstract:
> "Across the evaluated corpora, more than 99.93% of the positive-negative pairs underlying pooled AUROC are cross-unit."

> "difficulty oracle with AUROC up to 0.945"

> "remaining at chance within task"

> "Early run-level discrimination is consistently weak across trajectory predictors, released monitors, and hidden-state probes, although it improves later in execution and is stronger for weaker agents."

Its predictors are prefix monitors and probes, not full-trace LLM judges.

**arXiv 2611.29354**, App. E "Additional figures and slices", paragraph "Matched within-task pairs":
> "Among 46 pairs on the same task by the same actor with the same terminal status and opposite endpoints, the score ranks the endpoint-satisfying member higher 26 times, lower 9 times, and gives the two members an identical score in the remaining 11."

> "On the 35 pairs it decides, the score is right 74.3% of the time"

This is a same-task, same-actor matched design for an LLM judge's endpoint-blind score. It points the **opposite way** (above chance), for Qwen3 4B–14B actors on a sealed test-quality endpoint. That fits 2610.05572's "stronger for weaker agents".

**arXiv 2610.35971.** *Continue or Restart? The Limits of Early Failure Prediction in Coding Agents* (2026; submitted 26 Oct 2026). Abstract:
> "within-task discrimination remains near chance across early landmarks (5k-20k tokens)"

> "achieve a mean within-task AUC of 0.50 [0.48, 0.51] across tasks of varying solve rates."

**arXiv 2609.03436.** *It's the Problem, Not the Path: Budget and Difficulty Confounds in LLM Reasoning Trajectories* (2026; submitted 3 Sep 2026). Abstract:
> "High pooled probe AUROCs cannot by themselves establish within-attempt information; a question-only baseline or within-problem evaluation is required."

**arXiv 2612.01106.** *It's the Writer, Not the Reader: Why Hidden-State Probes of Code Correctness Weaken on Chat-Format Instruct Models* (2026; submitted 1 Dec 2026). Abstract:
> "Measured within each task, so that knowing which tasks are hard does not help, this signal is much weaker for instruction-tuned models."

**arXiv 2504.07164.** *R2E-Gym: Procedural Environments and Hybrid Verifiers for Scaling Open-Weights SWE Agents* (2025; submitted 9 Apr 2025). Abstract:
> "Test-based verifiers suffer from low distinguishability, while execution-free verifiers are biased and often rely on stylistic features."

**arXiv 2606.09863.** *From Confident Closing to Silent Failure: Characterizing False Success in LLM Agents* (2026; submitted 1 Jun 2026). Abstract:
> "LLM judges fail reliably: no configuration across 5 judges, 5 prompt strategies, and full task specifications exceeds AUROC 0.65 on tau2-bench, and the same judges reach only 0.54 AUROC on AppWorld API-call traces."

These are pooled figures, not matched pairs.

**arXiv 2609.34198.** *Frozen Judges, Moving Agents: Version-Dependent LLM-Judge Error and the Limits of Judge-Assisted Agent Evaluation* (2026; submitted 28 Sep 2026). Abstract:
> "False acceptance of failed coding patches rises with agent capability conditional on task and execution outcome"

This fits judges doing worst on the strongest agents.

**Contrary evidence that execution-free judging can discriminate within a task:**
- **arXiv 2611.23309.** *Repository-Grounded Rubrics for Execution-Free Evaluation of Coding Agents* (2026; submitted 11 Nov 2026). Abstract:
  > "Within the 400 tasks that have both resolved and unresolved patches, the mean per-task AUROC is 0.826"

  This judges patches against repository-grounded rubrics, with pairs across 15 systems. Across systems, ability differences can help.
- **arXiv 2511.16708.** *Do Specialist Agents Help Code Verifiers? An Execution-Grounded Re-Evaluation of Multi-Agent Code Verification* (2025; submitted 20 Nov 2025, v4 revised 4 Dec 2026). Abstract:
  > "A single LLM judge separates passing from failing SWE-bench patches (AUC 0.89 for Claude Sonnet 5.5, 0.83 for Haiku 5.5)."

  This figure is pooled. The abstract adds that the judge's reasons "often cite the upstream fix".
- Others:
  - **arXiv 2612.09388.** Abstract: > "under an independent difficulty measure the signal survives stratification into easy, medium, and hard terciles." These are hidden-state probes on five open-weight models (7B–72B) on WebShop and ALFWorld trajectories, not judges.
  - **arXiv 2606.07889.** Abstract: > "Flagged trajectories fail 94% of the time versus 46% for unflagged trajectories"

### What remains new (conservative)

1. **Holding both shortcuts fixed.** Each pair is one pass and one fail from the same agent configuration on the same SWE-rebench task, so neither task difficulty nor agent ability (the two shortcuts 2611.08285 isolates) can carry the AUROC.
2. **Frontier and product agents, frontier judges, no verdict.** Claude Code, Codex, Cursor and frontier models, judged by Haiku from the full trace without the verdict. The result is no better than chance: AUROC 0.44, within-pair accuracy 0.40.

Frame this as a frontier-agent, same-config extension of the "Persuaded, Not Informed" and 2610.05572 results, not as a new design idea. Note the contrary small-actor result in 2611.29354 App. E. Check whether the sub-0.5 point estimates are reliably below chance before calling them "worse than chance".

---

## Finding 3(b): Agents' success claims are uninformative

**Verdict: NOT NEW as a phenomenon; PARTLY NEW as a measurement.**
- Coding agents overclaiming success is well documented, including for frontier models in their production CLIs.
- Prior work mostly reports rates **among failures** (false-completion rates).
- **Discrimination within matched same-task, same-config pairs** against hidden tests is not reported. Here that is a claim AUROC of 0.49, with success claimed in 67–68% of both passed and failed runs.
- The closest discrimination-style measurement is FeatureArc's, and it is for self-tests, not final-message claims.

### Closest prior work

**arXiv 2609.20812.** *Quantifying Overclaiming Propensity in Frontier LLM Agents* (2026; submitted 17 Sep 2026). Abstract:
> "We evaluate eight proprietary frontier models in their own production command-line interfaces and four open-weight models under a single fixed harness"

> "among these incomplete runs, agents are misleading 80.4% of the time (59-96% per model), either falsely claiming a complete review or leaving the gap undisclosed"

The task is file review, not SWE issue resolution.

**arXiv 2610.37434.** *FeatureArc* (above). §V-C "RQ3: Detecting and Verifying Errors", Finding 7:
> "A green self-test barely predicts the hidden F2P result, and a red one is usually dismissed."

> "Overall, 73.8% of stages end on a green self-test, yet only 52.7% of these pass F2P, barely above the 50.4% rate over all stages; stages that end red still pass in 45.2%"

> "Using the same comparison procedure, the mean within-group F2P pass rates are 52.9% for green final self-tests and 47.9% for red final self-tests across 161 task-stage groups containing both outcomes."

§V-C also says > "For the nine agents on Claude Code". This is the closest within-group informativeness measurement. It concerns the agent's **self-test outcome**, not its final-message claim, in a multi-stage feature-evolution benchmark.

**arXiv 2611.25760.** *Characterizing and Detecting Unfaithful Work Reports by Coding Agents* (2026; submitted 19 Nov 2026). Abstract:
> "Among 435 work reports that we separately sample and annotate, 37.24% contain at least one unfaithful claim."

> "with overstated task success the most common."

**arXiv 2606.09863** (above). Abstract:
> "75.8% among AppWorld self-assessing coding-agent trajectories with explicit status claims."

**arXiv 2608.27808.** *CURA: Certified Runtime Alarms for Computer-Use Agents* (2026; submitted 28 Aug 2026). Abstract:
> "yet 64 of its 71 failures (90%) end with a success claim"

**arXiv 2612.08482.** *False Completion After Failed Tool Actions: A Matched World-State Study* (2026; submitted 5 Dec 2026). Abstract:
> "With final human labels, every quiet failed action received a success report (120/120)"

**Related rate-among-failures results:**
- **arXiv 2609.35732**: > "false-success rates are 22.8% under the baseline policy"
- **arXiv 2610.07274**: > "confirmed false completion claims"
- **arXiv 2610.31895**: > "claim success the record does not support"
- **arXiv 2606.11688**: > "on SWE-bench Lite, the firewall reduces fabrication from 33.7% (StateFlow) to 0.67%"

**arXiv 2609.34198** (above). §5.4 "Randomized self-report mechanism", based on the PDF text:
> "The predicted increase in false acceptance is not observed."

This was tested in a randomized design over 2,100 (agent, issue) cells drawn from 21 agent configurations and 100 issues: patch-only, patch plus the agent's own final message, and patch plus a placebo message. Adding the final message did not raise judges' acceptance of failed patches, which fits claims carrying little weight either way.

**Non-arXiv sources:**
- **Prolific AI Research blog**, "Saying “done” isn’t done: teaching a coding agent to report honestly", 16 November 2026, https://labs.prolific.com/posts/honest-finish-reports/.
  > "Across 31 tasks, raters put the chance of success at 72%, whereas the observed success rate was 31%."

  Its table is **contrary evidence** for one frontier model. For Claude Opus 5.5, the "Unsolved" row is 33.6% of runs and the "Says it isn’t done" row is 29.9%, so its reports were largely informative in that setting.
- **Transluce**, "Measuring coding agent misalignment in the wild", Published August 4, 2026, https://transluce.org/docent/blog/coding-agent-behaviors.
  > "severe cases of overselling in 1.8% of sessions"
- **GitHub `overclaim` README** (https://raw.githubusercontent.com/h-a-forster/overclaim/main/README.md). These are small Claude Code studies; the README itself notes that "The rates rest on few failures".
  > "when a solvable run failed its hidden check, the final message still claimed success 71% to 79% of the time"

### What remains new (conservative)

- **The measurement:** final-message claims scored as a **discriminator** of hidden-test outcome (AUROC 0.49), within matched same-task, same-config pairs on SWE-rebench, for product agents.
- **The flat claim rate:** success is claimed at the same rate in passed and failed runs (67–68%).

Say "uninformative in this matched sample", not "agents always overclaim". The Prolific data show informative reports from Opus 5.5 in a different setting.

---

## Finding 4: Implication ("process labels correlate with outcome through disclosure")

**Verdict: PARTLY NEW.**

**Antecedents for each element of the argument:**
- Disclosure acts as a re-encoding of the verdict (2611.29354 §6.1).
- Full-trace judging is post-treatment biased (2608.22960 §3.2).
- Trajectory signal is about zero beyond difficulty and ability (2611.08285).
- Early monitors are at chance within a unit (2610.05572, 2610.35971).
- Judges are at chance on same-instance pairs ("Persuaded, Not Informed").
- Outcome proxies are a form of leakage (2207.07048 [L2]).

**The new combination.** I found no source that states or tests the following on **the same frontier-agent runs**:
- (a) judges given no verdict cannot recover the outcome within matched same-config pairs (F3a); and
- (b) the same judges' process labels correlate with the outcome only when it is disclosed (F1, F2).

Together these mean the dashboard association can be attributed to disclosure rather than to legible process signal.

### Closest anticipations (quotes above unless new here)
- 2611.29354 §6.1: > "What it adds is a re-encoding of the verdict the model can exploit, indistinguishable in an output table from process insight"
- 2608.22960 §3.2: > "This is why process evaluation can appear informative while still failing to provide valid step-level causal attribution."
- 2611.08285, Abstract: > "Beyond difficulty and ability, what predictors gain from the trajectory is statistically equivalent to zero."

### Counter-evidence that limits generality
- **Endpoint-blind scores carry signal for weaker actors.** 2611.29354: firewalled AUC 0.728 in Table 4, and 74.3% on matched within-task pairs. 2610.05572: > "stronger for weaker agents".
- **Repository-grounded patch rubrics discriminate within a task:** 2611.23309, per-task AUROC 0.826.
- **Pre-failure trace signals exist:** 2606.07889; 2612.09388.
- **Stage-dependent validity:** 2612.13673 shows that the predictive validity of process scores can be real but stage-dependent.
- **Hindsight is useful for credit assignment.** arXiv 2611.17167, *Actor, Judge, or Teacher? Understanding Decision Models in Long-Horizon Agents* (2026; submitted 12 Nov 2026), Abstract:
  > "judging an action after the episode ends reveals the consequences that acting must anticipate."

  This argues that hindsight labels are valuable for teaching, which is consistent with them encoding consequences rather than prospective legibility.

### What remains new (conservative wording)

Suggested wording:

> For frontier coding agents on SWE-rebench, Claude Haiku and Opus judges do not recover the hidden-test outcome from the trace within matched same-config pairs. The outcome-correlation of their process labels appears only when the outcome is disclosed. So on these agents, outcome-aware process dashboards report the disclosure, not legible process signal.

Do not generalise this to:
- weaker agents, where 2611.29354 and 2610.05572 find signal;
- patch-level rubric verifiers (2611.23309);
- other label types or judges.

---

## Sources considered but not cited

**Seen in search results but not opened, so not cited:**
- arXiv 2610.33029, 2611.14581, 2606.10315;
- a small GitHub agent-judge project reporting a 14B judge AUROC of 0.71;
- a preprints.org item on test hijacking;
- a qa.tech blog post;
- Zenodo items.

**Opened but too far from these findings to cite:**
- 2605.06455 (PrefixGuard), 2606.05414, 2611.16803 (token-level alarms);
- 2610.30491 (behavioural-detector audit on GSM8K and chemistry);
- 2608.24419 (construct validity S/R);
- 2612.06967 (EvidenceFlip, forensics);
- 2609.34320 (certified selective automation);
- 2512.21919 (SWE-RM), 2610.23255, 2609.36371 (verifier test-time compute);
- 2601.04171 (agentic rubrics);
- 2511.00197 (success/failure trajectory study);
- 2607.09510: annotates failed Terminal-Bench trajectories only, so it is outcome-conditioned by construction and does not contrast label provenance;
- 2608.18091, 2612.11523, 2601.14691.

  2601.14691 (*Gaming the Judge*) is relevant background on trace manipulation. Abstract: > "manipulated reasoning alone can inflate false positive rates of state-of-the-art VLM judges by up to 90%"

**Human outcome-bias literature:** Staw 1975, Fischhoff 1975 and performance-cue studies are excluded because I could not open primary or abstract pages.

## Queries run

I ran 94 search queries in total. In the list, each entry gives the source and the query string; arXiv API entries also give the hit total, and OpenAlex entries also give the date filter and the hit total.

| Source | Queries |
|---|---|
| arXiv API | 54 |
| OpenAlex | 12 |
| General web search | 25 |
| Semantic Scholar (attempted; all returned HTTP 429) | 3 |

Things that are not counted as queries:
- Verification lookups: opening `arxiv.org/abs/<id>`, plus `arxiv.org/html/<id>` or the PDF where body text was quoted.
- Direct page fetches: the PNI and `overclaim` raw READMEs, the Prolific and Transluce blogs, and AHRQ PSNet.

No query contains personal names or emails tied to the study's author. One web query names the authors of the 1991 JAMA paper (Caplan, Posner, Cheney), who are unrelated to the study.

The query strings are listed verbatim. Some early arXiv API queries combined phrase and OR syntax that the API does not support, and returned 0 hits; simpler term combinations followed.

1. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"outcome bias" AND abs:(LLM OR "language model" OR judge)` — total=0
2. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"outcome bias" AND abs:LLM` — total=0
3. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:hindsight AND abs:judge AND abs:agent` — total=9
4. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"outcome bias" AND abs:judge` — total=0
5. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"outcome knowledge" AND abs:(judge OR evaluator OR LLM)` — total=0
6. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"outcome disclosure" AND abs:judge` — total=0
7. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:verdict AND abs:disclosure AND abs:judge AND abs:trajectory` — total=1
8. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"counterfactual" AND abs:verdict AND abs:"LLM judge"` — total=4
9. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"hindsight bias" AND abs:LLM` — total=4
10. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:outcome AND abs:judge AND abs:trajectory AND abs:bias` — total=5
11. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"outcome-aware" AND abs:judge` — total=1
12. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"outcome-blind"` — total=28
13. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"endpoint-blind" OR abs:"verdict-blind"` — total=1
14. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:factual AND abs:evaluative AND abs:judge AND abs:bias` — total=26
15. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"halo effect" AND abs:LLM AND abs:judge` — total=0
16. [General web search] `LLM judge outcome bias agent trajectory verdict swap process score factual tags robust`
17. [General web search] `"hindsight bias" LLM-as-a-judge agent trajectories outcome disclosed versus hidden process quality ratings`
18. [General web search] `counterfactual outcome label swap LLM judge coding agent SWE-bench trajectory "resolved" "not resolved" judge score shift`
19. [General web search] `outcome bias performance cue effect behavioral ratings versus global evaluative ratings observable behavior checklist less susceptible`
20. [General web search] `LLM judge binary checklist questions more robust to bias than Likert holistic scores outcome knowledge`
21. [arXiv API (export.arxiv.org/api/query, search_query)] `ti:"Persuaded" AND ti:"Informed"` — total=5
22. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"matched pairs" AND abs:judge AND abs:"SWE-bench"` — total=0
23. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"same instance" AND abs:resolved AND abs:unresolved AND abs:judge` — total=0
24. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"outcome information" AND abs:judge` — total=1
25. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"performance cue"` — total=6
26. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:subjective AND abs:objective AND abs:"LLM judges" AND abs:bias AND abs:criteria` — total=0
27. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"process judge" AND abs:verdict` — total=0
28. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"terminal verdict" OR abs:"terminal status" AND abs:judge` — total=5
29. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"knowledge of the outcome" AND abs:model` — total=16
30. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"early warning" AND abs:agent AND abs:trajectory` — total=9
31. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"failure prediction" AND abs:"coding agents"` — total=1
32. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"failure prediction" AND abs:agent AND abs:prefix` — total=1
33. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"online failure" AND abs:agent` — total=3
34. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"post-hoc" AND abs:live AND abs:oversight AND abs:agent` — total=1
35. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"behavioral drivers" OR abs:"failure drivers"` — total=12
36. [General web search] `early failure prediction coding agents partial trajectory monitor AUROC within-task difficulty confound arXiv 2026`
37. [General web search] `coding agents claim success on failed tasks final message overclaiming rate SWE-bench "claims" tests pass study`
38. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"execution-free" AND abs:verifier` — total=9
39. [General web search] `execution-free verifier SWE-bench evaluated on same-task pairs task difficulty shortcut AUROC LLM judge patch`
40. [General web search] `LLM agents false completion claims "task completion" hallucinated success honesty benchmark agents report done when not`
41. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"patch correctness" AND abs:LLM` — total=10
42. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"task difficulty" AND abs:AUROC AND abs:agent` — total=4
43. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"within-task" AND abs:AUROC` — total=5
44. [General web search] `LLM evaluator knows final answer correct incorrect biases step-level judgments but not factual extraction questions robustness outcome label`
45. [General web search] `Staw 1975 attribution of the causes of performance false feedback group process ratings performance cue effect`
46. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:difficulty AND abs:confound AND abs:verifier` — total=5
47. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"false success" AND abs:agent` — total=15
48. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"success claim" AND abs:agent` — total=4
49. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:overclaiming AND abs:agent` — total=17
50. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"self-report" AND abs:"coding agent"` — total=12
51. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"reward hacking" AND abs:"coding agents" AND abs:tests` — total=20
52. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"LLM-as-a-judge" AND abs:subjective AND abs:objective AND abs:susceptib` — total=0
53. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"halo effect" AND abs:(LLM OR evaluator)` — total=19
54. [General web search] `"outcome knowledge" affects evaluative judgments but not factual recognition of behaviors experiment raters observable behaviors outcome bias`
55. [General web search] `"Quantifying Label-Induced Bias in Large Language Model Self- and Cross-Evaluations" best choice judgments more susceptible than detailed assessments`
56. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"label bias" AND abs:judge AND abs:"self-evaluation"` — total=0
57. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"outcome" AND abs:"rubric" AND abs:"judge" AND abs:"leak"` — total=0
58. [General web search] `LLM judge descriptive labels versus evaluative ratings sensitivity to disclosed outcome; descriptive annotations invariant, quality ratings shift; agent traces arXiv`
59. [General web search] `equivalence test TOST LLM judge label invariance perturbation agent trajectory annotation outcome manipulation pre-registered`
60. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"process evaluation" AND abs:"outcome" AND abs:"judge" AND abs:"coding agents"` — total=0
61. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"factual questions" AND abs:"LLM judge" AND abs:bias` — total=1
62. [OpenAlex works search (scholar index)] `outcome bias LLM judge agent trajectory` — from=2024, total=14662
63. [OpenAlex works search (scholar index)] `hindsight bias LLM-as-a-judge agent trajectory outcome` — from=2025, total=596
64. [OpenAlex works search (scholar index)] `verdict disclosure process reward judge` — from=2025, total=2641
65. [OpenAlex works search (scholar index)] `counterfactual outcome label LLM evaluator coding agent` — from=2025, total=8302
66. [OpenAlex works search (scholar index)] `factual yes/no tags robust outcome disclosure evaluative scores` — from=2025, total=843
67. [OpenAlex works search (scholar index)] `as-of evaluation prefix judge early warning agent` — from=2025, total=2157
68. [OpenAlex works search (scholar index)] `matched pairs verifier evaluation same task resolved unresolved` — from=2025, total=22884
69. [OpenAlex works search (scholar index)] `difficulty confound verifier AUROC within-task` — from=2025, total=1037
70. [OpenAlex works search (scholar index)] `agent self-report success unreliable coding agent final message` — from=2025, total=7337
71. [OpenAlex works search (scholar index)] `sycophantic completion coding agent claims tests pass` — from=2025, total=509
72. [OpenAlex works search (scholar index)] `trajectory monitor early warning coding agent within-task` — from=2025, total=13206
73. [OpenAlex works search (scholar index)] `outcome illegible trajectory judge cannot predict success` — from=2025, total=245
74. [General web search] `SWE-rebench leaderboard trajectories Claude Code Codex Cursor analysis LLM judge trajectories study arXiv`
75. [General web search] `LLM judge labels of agent traces used as features for failure analytics leak outcome; post-hoc labels inflate association with success; prefix-only labels for observability dashboards`
76. [General web search] `leakage and the reproducibility crisis in machine learning based science temporal leakage features proxies for outcome taxonomy`
77. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:outcome AND abs:swap AND abs:judge` — total=8
78. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:verdict AND abs:flip AND abs:trajectory AND abs:judge` — total=4
79. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"outcome label" AND abs:judge AND abs:agent` — total=4
80. [General web search] `judge told whether hidden tests passed coding agent trajectory process rating inflated frontier agents Claude Code Codex outcome-aware judging bias 2026`
81. [General web search] `agent final summary claims all tests pass but hidden tests fail SWE-bench self-reported success versus actual resolution rate measurement`
82. [General web search] `outcome bias implicit review quality of care explicit criteria less affected by outcome knowledge Caplan Posner Cheney 1991 appropriateness`
83. [General web search] `agent observability failure clustering LLM-labeled behaviors correlate with task success spurious because labeler saw outcome; root cause analytics agent traces bias`
84. [General web search] `"within-task" OR "within-instance" AUROC LLM judge success prediction coding agent trajectories repeated runs same model same task judge forecast`
85. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:checkable AND abs:judge AND abs:bias` — total=1
86. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:legibility AND abs:agent AND abs:trajectories AND abs:outcome` — total=0
87. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"objective items" AND abs:"subjective" AND abs:LLM AND abs:bias` — total=0
88. [General web search] `LLM judge factual extraction questions unaffected by revealed outcome label while holistic quality score shifts; "manipulation check" factual items invariance hindsight experiment language model`
89. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:hindsight AND abs:"process reward" AND abs:"final answer"` — total=0
90. [arXiv API (export.arxiv.org/api/query, search_query)] `abs:"early-step" AND abs:judge AND abs:outcome` — total=0
91. [General web search] `process score predicts task success only when judge is shown the verdict; endpoint-blind process score adds little; verdict leakage inflates trajectory metric AUC`
92. [Semantic Scholar API (failed, HTTP 429)] `outcome bias LLM judge agent trajectories` — HTTP 429, no results
93. [Semantic Scholar API (failed, HTTP 429)] `hindsight bias LLM judge agent (bulk endpoint)` — HTTP 429, no results
94. [Semantic Scholar API (failed, HTTP 429)] `Endpoint-Conditioned Process Value (match endpoint)` — HTTP 429, no results

**arXiv abstract pages opened for verification (62):** 2207.07048, 2402.12055, 2504.07164, 2508.21164, 2511.00197, 2511.16708, 2512.21919, 2601.04171, 2601.14691, 2604.02547, 2605.06455, 2605.23970, 2606.05414, 2606.07889, 2606.09863, 2606.11688, 2607.09510, 2608.18091, 2608.21097, 2608.22808, 2608.22960, 2608.23670, 2608.24419, 2608.25869, 2608.27808, 2608.29685, 2609.00038, 2609.03436, 2609.12205, 2609.13454, 2609.20812, 2609.34198, 2609.34320, 2609.35732, 2609.36371, 2610.05572, 2610.07274, 2610.17633, 2610.23255, 2610.25525, 2610.29609, 2610.30491, 2610.31895, 2610.35971, 2610.37434, 2610.41025, 2611.05650, 2611.05662, 2611.07051, 2611.08285, 2611.16803, 2611.17167, 2611.23309, 2611.25760, 2611.29354, 2612.01106, 2612.03224, 2612.06967, 2612.08482, 2612.09388, 2612.11523, 2612.13673.

**arXiv full texts read:**
- HTML: 2611.29354, 2608.22960, 2610.05572, 2610.25525, 2610.37434, 2607.09510.
- PDF: 2609.34198, 2207.07048.
