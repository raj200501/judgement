# R7: Competitive landscape for agent observability, evaluation and improvement (as of 2026-12-09)

**Scope.** This note covers features that overlap Judgment Labs' (JL) thesis: automatic issue discovery, clustering, judges and online monitoring, judge alignment, trace search, offline tests, turning production data into evals/datasets/RL, cheap judges, and statistical rigor. Most sources are vendor docs and changelogs, so the claims are unverified.

**Method gap.** The shared web-search budget ran out partway through. AWS, OpenAI, Google and Microsoft offerings are barely covered.

## 1. Headlines

- **The loop "discover → issue → fix PR → eval" is now table stakes.** Each of these groups production failures into named issues automatically: LangSmith Engine (May 2026), Arize Signal (Jul), Braintrust Topics and Patterns, Galileo Signals, Datadog Patterns and Bits Evals, Raindrop, W&B Weave Signals, Laminar, Atla and Lemma. Most also suggest fixes or open PRs and can create an eval in one click. JL's claims "Discover the issues hiding in production" and "test fixes offline" no longer set it apart.
- **Cheap judges are becoming a commodity, partly through one shared supplier.** TypeSafe's Jev is a "System One" decision model (launched Sep 2026, $40M seed). Arize, Datadog, Galileo and Confident AI have integrated it. Galileo also sells its own Luna small judges, and Laminar trained its flow-1 analyzer with RL. JL's Nov 23 post uses TypeSafe's own category name, "System One models". If JL's 600x cost result runs on Jev, that cost edge is not proprietary. This is an inference I have not verified.
- **Statistical rigor is thin.** Two vendors lead:
  - Raindrop Experiments reports a 95% confidence interval (CI) and a p-value on deltas between groups of traffic.
  - Confident AI flags anomalies with a MAD z-score, tests rate regressions at p≤0.05, and reports Cramér's V.

  Nobody propagates judge error into reported numbers, and nobody adjusts for confounding.
- **Consolidation.**
  - Galileo went to Cisco/Splunk (deal closed May 2026).
  - ClickHouse bought Langfuse (Jan 2026).
  - Beacon bought Haize Labs (Sep 2026).
  - Elastic agreed to buy HoneyHive (Nov 2026).

  Since Dec 2026, Braintrust Patterns can analyze data stored in Datadog, Langfuse, LangSmith or Arize without migrating it. Analysis is coming apart from storage.
- **Infrastructure players are moving into "production data → training".** LangSmith SmithTune does supervised fine-tuning (SFT) on trajectories. W&B/CoreWeave offer Serverless RL with RULER, which uses an LLM judge as the reward. Patronus raised a $50M Series B to build RL "Digital World Models". Palo Alto Networks is buying Applied Compute, a post-training company, for $4.5B.

## 2. Company by company

| Company | What ships (overlap with JL) | Statistical rigor | Causal | RL / improvement loop |
|---|---|---|---|---|
| **Braintrust** ($80M Series B, Feb 2026) | **[Topics](https://braintrust.dev/blog/topics-ga)** (GA Jun 2026): each trace gets facet summaries (Task, Issues, Sentiment or custom), which are clustered, named by an LLM and queryable in SQL. **[Patterns](https://docs.braintrust.dev/observe/patterns/index.md)**: the Loop agent investigates, assigns severity, sends alerts and opens fix PRs. It also runs on other vendors' stores ([changelog](https://docs.braintrust.dev/changelog)). Judges built on the Decisions API return a probability for each choice. | [Experiment comparisons](https://www.braintrust.dev/docs/evaluate/compare-experiments) show row deltas, regression counts and an undocumented grade. No CIs. "Impact" means the number of affected users. | No | Loop rewrites prompts and scorers. Logs can be copied into datasets. |
| **LangSmith** | **[Insights](https://docs.langchain.com/langsmith/insights)**: categories built from ≤500 sampled traces, then assigned continuously. **[Align Evals](https://langchain.com/blog/introducing-align-evals)**: agreement percentage between judge and humans. **[Engine](https://langchain.com/blog/introducing-langsmith-engine)** (May 2026): turns errors, eval failures and anomalies into issues, then drafts PRs, an online evaluator and dataset rows. **[AI Search](https://www.langchain.com/blog/the-agent-lake)** (Nov 2026): natural-language semantic filtering over traces. | Category trends. A Slack digest flags category share moves of 5 percentage points or more. No tests. | Only that an issue "correlat[es] with a deployment". | [SmithTune](https://docs.langchain.com/langsmith/smithtune): SFT on selected trajectories. Its docs note the scores measure imitation of recorded behavior, not task success. Engine v2 tries candidate fixes "until it finds one that resolves the issue" ([post](https://www.langchain.com/blog/langsmith-engine-agents-fine-tuning-trajectories)). |
| **Arize** | **[Signal](https://arize.com/blog/from-signal-to-pr/)** (Jul 2026): every 6 hours, groups failures into ranked issues with a root cause, a proposed fix and an optional PR. The Alyx agent builds "Decision Judges". Agent-as-a-Judge is on every plan ([Sep 2026](https://arize.com/blog/new-in-arize-ax-september-2026-updates/)). [Arize benchmark](https://arize.com/blog/decision-models-cut-llm-evaluation-costs/): 1k judgments cost $0.05 with Jev versus $14.30 with Opus 5. | [Alignment](https://arize.com/docs/ax/evaluate/align-evals-to-human-feedback): accuracy, confusion matrix and per-label precision/recall; it stops at 75–85% agreement. No CIs. | No | Prompt optimization. |
| **Galileo** (now Splunk) | Signals (Jan 2026): clusters failures, finds root causes and suggests fixes. Luna-2 small judges claimed to run on 100% of traffic. Luna Studio fine-tunes custom judges. Autotune rewrites judge prompts from human feedback ([release notes](https://docs.galileo.ai/release-notes)). | Can score a metric against labels (macro-F1 or RMSE). | No | Judge training. |
| **Raindrop** (Series A Sep 2026, $50M total; [TNW](https://thenextweb.com/news/raindrop-series-a-50m-crv-agent-failures-simulations)) | Signals: describe a behavior in natural language and get a few-shot classifier. Deep Search; Issue Detection; Triage Agent; per-PR Change Reports. Simulate (early access) replays PRs. | **Strongest found.** [Experiments](https://www.raindrop.ai/docs/platform/experiments) shows a 95% CI, a p-value, a sample check and a better/worse/mixed verdict. | Cohorts are drawn from existing traffic with no adjustment for confounders. | Simulation only. |
| **Langfuse** (ClickHouse) | Open-source tracing, LLM judges, annotation, experiments. No automatic clustering. | [Score Analytics](https://langfuse.com/docs/evaluation/evaluation-methods/score-analytics) gives Cohen's κ, F1 and correlations for judge–human agreement. No CIs. | No | Integrates with ART. |
| **W&B Weave** (CoreWeave) | [Weave Signals](https://forge.coreweave.com/wandb/wandb_fc/product-announcements-fc/reports/New-in-W-B-Weave-Observability-and-continuous-improvement-for-production-agents--VmlldzoxNzAzMTcxNg) auto-flag frustration, unsafe content and code failures. Monitors run online evals. | Drift charts only. | No | **Most complete judge-to-reward stack:** [Serverless RL](https://wandb.ai/wandb_fc/product-announcements-fc/reports/Introducing-Serverless-RL--VmlldzoxNDY0MDIzOQ) uses ART (GRPO) with RULER LLM-judge rewards ([CoreWeave loop](https://coreweave.com/blog/coreweave-closes-the-loop-between-training-and-inference)). No protections against reward hacking found. |
| **Transluce Docent** | Clusters and searches transcripts. Rubric refinement turns a fuzzy behavior into a "decision procedure" a judge can apply. Used on RL rollouts and checkpoint regressions. | The [docs](https://docs.transluce.org/analysis/best-practices.md) say LLM comparisons are for "proposing hypotheses, not validating them". | No | Labs use it to catch reward hacking in RL runs. |
| **Patronus AI** | [Percival](https://venturebeat.com/ai/patronus-ai-debuts-percival-to-help-enterprises-monitor-failing-ai-agents-at-scale) agent debugger. **[TRAIL](https://arxiv.org/html/2505.08638v3)**: 148 traces; the best model reaches about 11% joint accuracy. In 2026 it pivoted to RL environments ([$50M Series B](https://techcrunch.com/2026/06/25/patronus-ai-lands-50m-to-build-digital-worlds-that-stress-test-ai-agents/)). | TRAIL is the only public benchmark for finding the faulty step in agent traces. | No | Simulators and training environments. |
| **Datadog** | Patterns (DASH 2026) clusters interactions automatically. [Bits Evals](https://www.datadoghq.com/blog/bits-evals/) (Jun 2026 preview) adds root-cause taxonomies, evaluator bootstrapping and experiment analysis. | [Jev guidance](https://datadoghq.com/blog/jev-evals-agent-observability): track judge confidence as its own metric, so "evaluator less sure" isn't read as "agent worse". No CIs. | No | Automations open PRs. |
| **Confident AI** | Confident Monitor (Oct 2026). [Metric Alignment and Flaky-Metric Detection](https://www.confident-ai.com/docs/changelog/2026/9/11). | **Second-best.** [Drift](https://www.confident-ai.com/blog/launch-week-q3-2026-day-2-drift): anomaly flags at modified z ≥ 3.5 and rate tests at p ≤ 0.05, with segments ranked by impact. [Category Correlation](https://www.confident-ai.com/blog/launch-week-q3-2026-day-3-category-correlation) reports Cramér's V. No multiple-comparison control. | Says correlation isn't causation, yet labels drift as "caused" by a configuration. | Failing traces become evals. |
| **Laminar** ($3M seed, Mar 2026) | Signals: a natural-language question is extracted from every trace and grouped into patterns. SQL and full-text search. 20x trace compression. **[flow-1](https://laminar.sh/blog/flow-1)** (Oct 2026), an RL-trained trace analyzer: detection F1 0.835 versus 0.890 for Opus 5, at about 1/23 of GPT-6-sol's cost per trace. | Precision, recall and F1 on 523 traces, point estimates only. | No | Uses RL to train its own analyzer. |
| **Comet Opik** | [Agent Optimizer](https://www.comet.com/site/blog/self-optimizing-agents/): seven algorithms, including GEPA and a reflective root-cause method. | Validates on held-out data. | No | Prompt and tool optimization. |

**Others**

- **Sentry:** agent tracing and the [Seer Agent](https://sentry.io/about/press-releases/sentry-launches-seer-agent/) for investigation. No quality judges.
- **Haize Labs:** Verdict, a framework that scales judge-time compute. [Acquired by Beacon](https://thenextweb.com/news/beacon-acquires-haize-labs-ai-reliability-real-economy) and now off the market.
- **HoneyHive:** being acquired by [Elastic](https://elastic.co/blog/elastic-and-honeyhive).
- **Atla:** moved from its Selene judge to an "[improvement engine](https://www.ycombinator.com/launches/OLM-atla-the-improvement-engine-for-ai-agents)": per-step errors, then clusters, then PR-sized fixes.
- **Maxim AI:** [simulation and evals](https://getmaxim.ai/evals).
- **Scorecard:** simulation.
- **Coval:** voice-agent simulation and monitoring ([$28M Series A](https://thenextweb.com/news/coval-28m-series-a-voice-ai-testing)).
- **Openlayer:** tests and guardrails.
- **2026 entrants:**
  - [Lemma](https://www.unite.ai/lemma-raises-2-3m-pre-seed-to-tackle-silent-ai-agent-failures-in-production/) ($2.3M): issues, then fixes, then online evals.
  - [Respan](https://siliconangle.com/2026/03/18/respan-raises-5m-bring-proactive-observability-ai-agents/) ($5M): automated evaluation agent.
  - [TypeSafe](https://infoq.com/news/2026/10/typesafe-ai-jev-released): makes Jev.
  - [Applied Compute](https://securityweek.com/palo-alto-networks-to-buy-ai-startup-applied-compute-for-4-5-billion): post-training.

**Note:** Lightspeed backs JL, Raindrop and Patronus.

## 3. White space: what nobody clearly offers

The confidence column says how sure I am that no vendor offers the capability.

| Capability | Closest existing | Confidence |
|---|---|---|
| **Estimates corrected for judge error.** Prevalence, trends and A/B deltas with CIs that account for the judge's false positives and false negatives, using a small human-audited sample (prediction-powered-inference-style estimators). | Raindrop's CIs cover sampling error only. Agreement metrics (Langfuse κ, Galileo F1, Arize precision/recall) are never fed into the dashboard numbers. | High |
| **Causal "which behavior matters".** Effect of a behavior on outcomes, adjusted for task or scenario difficulty. | Issues are ranked by severity × affected share (Engine, Patterns, Signal). Cramér's V is correlation only. | High |
| **Counterfactual fix validation.** Predict a fix's production effect with uncertainty: reweight replays or offline sets to the live scenario mix, correct for winner's curse across many candidate fixes, then confirm after deploy with a pre-registered test. | Engine v2's search-until-pass. Braintrust "test the fix with an eval". Simulators from Raindrop, Patronus and Coval. None quantify how well results carry over to production. | High |
| **Alerting with error-rate control at scale.** Sequential tests that stay valid under continuous monitoring, false-discovery control across thousands of monitors, and separate tracking of judge drift versus agent drift. | Confident's z ≥ 3.5 and p ≤ 0.05 checks. LangSmith's 5-point digest. Datadog's advice to log confidence separately. | Medium |
| **Validated discovery.** Measured recall of issue discovery on seeded known failures, plus cluster stability across reruns. | Laminar's per-trace benchmark. TRAIL. | Medium-high |
| **Reward validity.** Test how easily the policy can exploit a judge (Goodhart) before using it as an RL reward. | RULER; Docent forensics for labs; Haize (gone). | Medium |
| **Choosing what humans label.** Pick traces to annotate so they most reduce uncertainty in the numbers that drive decisions. | Routing low-confidence items to humans (Arize, Datadog). | Medium |

## 4. Three capabilities that would most set JL apart, with a credible research result

1. **Judge-error-aware measurement ("cheap labels, valid numbers").** Every number built on System One labels (prevalence, trends, slices, experiment deltas, alerts) would carry a CI that propagates judge error, corrected with a small, cleverly chosen human audit.
   - *Why:* cheap judges are now a commodity, so the defensible claim becomes "cheap *and* valid". This would also give JL's "Judge Alignment" feature a quantitative purpose.
   - *Result needed:* on real traffic, show that naive prevalence from a judge with roughly 90% accuracy is off by X percentage points and fires false alerts. Then show the corrected estimator reaches its stated coverage with N audits.

2. **Ranking issues by causal impact ("find the right hill", made operational).** Estimate which behaviors actually move outcomes, within JL's scenario buckets, using doubly robust or matched estimators. Rank issues by estimated impact, not frequency.
   - *Why:* every competitor ranks by count or severity. JL's thesis asserts this capability, but no one ships it.
   - *Result needed:* on semi-synthetic data (behaviors injected into real traces) and natural experiments from staged rollouts, show that frequency-based ranking misprioritizes and adjusted estimates recover the true ordering.

3. **Offline-to-production fix validation with guarantees.** "Test fixes offline" would output a predicted production delta with a CI. It would reweight to the current scenario mix and correct for selection bias across candidate fixes. Shipping would be followed by an anytime-valid sequential check.
   - *Why:* LangSmith, Braintrust and Arize all automate fix generation but validate on mined failure sets. That invites winner's curse and regression to the mean.
   - *Result needed:* show that pass rates on mined failure sets overstate realized gains, and that the corrected estimator predicts realized deltas.

**Runners-up:**
- A judge-exploitability audit, if JL pursues turning scores into rewards for RL.
- A public discovery-recall benchmark: cheap credibility, and it would expose competitors' unvalidated clustering claims.
