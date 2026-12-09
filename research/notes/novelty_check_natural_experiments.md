# Novelty check: "natural experiments from LLM sampling randomness in logged agent trajectories"

Adversarial prior-art review of the claim in `experiments/pilot/PILOT_FINDINGS.md` §3–4. Compiled 2026-12-09.

## How this check was done (and its limits)

- **WebSearch was not available.** The shared per-turn search budget (200 calls across all agents) was already used up
  when this check started, so **no WebSearch queries ran** (the brief asked for 15+). I did not get around the limit
  through search engines.
- Instead I picked candidates from prior knowledge and from the related-work and reference sections of the papers I
  fetched. I then checked each one against its **primary source** (arXiv abstract or HTML full text, the vendor page,
  or the dataset card) using ~25 WebFetch calls. Every work marked **[verified]** below was read this way. Works marked
  **[memory]** are standard references I did not fetch.
- So coverage is good for categories (2) and (3) (tree-structured RL, resampling interpretability), where the citation
  graph is dense. It is **weaker for (1) and (5)**: an explicit "LLM sampling as natural experiment" paper, or a vendor
  claiming causal estimates from passive logs, would be hard to find without search. A follow-up search list is at the
  end. Treat the verdict as provisional until it is run.

## The claim, broken into its parts

| # | Component | Short form |
|---|---|---|
| C1 | Structure | Repeated attempts on one task form a per-task prefix tree. Identical prefixes with later divergence are common. |
| C2 | Identification | At an exact action+observation-history node, divergence comes from decoding randomness, so the next action is as-if randomized given the history. |
| C3 | Estimator | Compare final outcomes across branches with node fixed effects, giving the policy-relative advantage Q^π(h,a) − V^π(h). |
| C4 | Data regime | Uses only passively logged data (pass@k, retries, GRPO groups, replays). No new rollouts and no simulator. |
| C5 | Use case | Causal analytics of interpretable agent behaviors (behavior classes), for observability. |
| C6 | Empirical critique | Dashboard-style "prevalence × association with failure" is confounded by task difficulty. It inflates effects and can flip sign. Cheap production adjustments do not fix it. |

## Closest prior works

Closeness scale: 10 = same contribution; 7–8 = same core mechanism used for a different purpose; 5–6 = same idea family
with one key difference (explicit resampling, correlational, or new runs); 3–4 = related principle; 1–2 = tangential.

| Work | What it does (relevant part) | Natural vs deliberate branching | Hits | Closeness |
|---|---|---|---|---|
| **Tran, Yao, Yu, "Exploiting Tree Structure for Credit Assignment in RL Training of LLMs" (P2T / TEMPO), arXiv 2509.18314, Sep 2025** [verified] | P2T "converts a group of responses into a prefix tree and computes nonparametric prefix values … by aggregating descendant outcomes". V(s_t) is the mean outcome of completions through s_t. TEMPO adds V(s_{t+1}) − V(s_t), which is nonzero only at branch tokens. No critic. The tree comes only from the GRPO group samples (G=6). No causal framing at all; branches are called "decision points". | **Natural** (mines existing group samples) | C1, C3, C4 | **8** |
| **Feng, Xue, Liu, An, "Group-in-Group Policy Optimization for LLM Agent Training" (GiGPO), arXiv 2505.10978, 2025** [verified] | For LLM agents: "retroactively constructs step-level groups by identifying repeated environment states across trajectories … without relying on auxiliary models or additional rollouts." Step advantage is the discounted return minus the anchor-group mean. More than 65% of ALFWorld states recur across trajectories. Matching uses **current-state identity** through a hashmap (plus a similarity variant at 0.9 threshold), **not full history**. No causal framing; repeats are attributed to loops and identical initial conditions. | **Natural** | C1, C3, C4 (agents) | **8** |
| **Sullivan & Koller, "GRPO is Secretly a Process Reward Model", arXiv 2509.21154, Sep 2025** [verified] | Completions in a GRPO group that share a prefix form "process sets", which form a tree. The implicit PRM gives each step "the mean outcome-level reward of the trajectories that begin with the prefix in question". It is trivial if prefixes do not overlap. They measured that **99.8%** of groups (G=6) produced non-trivial trees. They propose λ-GRPO. No causal or natural-experiment argument. | **Natural** | C1, C3, C4 | **7** |
| **Li et al. (AWS), "SALT: Step-level Advantage Assignment for Long-horizon Agents via Trajectory Graph", arXiv 2510.20022, Oct 2025** [verified] | Builds a graph from same-prompt agent rollouts. Edges merge when start state, action and next state all match. A state is the last h=3 observation-action pairs. Merged-edge advantages are replaced by their mean. "No modifications to the rollout procedure." Heuristic, with no causal analysis. | **Natural** | C1, C3, C4 (agents) | **7** |
| **Macar, Bogdan, Rajamanoharan, Nanda, "Thought Branches: Interpreting LLM Reasoning Requires Resampling", arXiv 2510.27484, Oct 2025** [verified] | Argues that a single CoT is inadequate and that the model's distribution must be studied. Measures a partial CoT's causal impact "by resampling only the subsequent text"; "studying distributions via resampling enables reliable causal analysis." Formalizes **on-policy vs off-policy interventions**: forced edits "understate or distort causal influence." Includes an agentic blackmail scenario. | **Deliberate** (explicit resampling) | C2 (on-policy sampling as a causal intervention), partly C5 | **6** |
| **Bogdan, Macar, Nanda, Conmy, "Thought Anchors: Which LLM Reasoning Steps Matter?", arXiv 2506.19143, 2025** [verified] | Counterfactual / resampling importance of CoT sentences, using **100 rollouts per sentence**, framed as an "intervention condition". Also offers an attention-masking alternative that is ~100× cheaper. Does not reuse existing shared-prefix samples. | **Deliberate** | C2, C3 (by intervention) | **5** |
| **Bigelow, Holtzman, Tanaka, Ullman, "Forking Paths in Neural Text Generation", arXiv 2412.07961, Dec 2024** [verified] | Resamples at **every token index** of a greedy base path: up to 10 alternate tokens (p≥5%), S=30 continuations each, ~1M tokens per path. Uses Bayesian change-point detection and survival analysis on outcome distributions to find "forking tokens". Does not use natural shared prefixes. No formal causal language. | **Deliberate** | C1-like concept (forking points), C3 by intervention | **5** |
| **Ge, Xie, Li, Pei, Zhang, "Who is Introducing the Failure? … via Spectrum Analysis" (FAMAS), arXiv 2509.13782, Sep 2025** [verified] | Replays a failing multi-agent task **k=20 times**. Counts how often agent-action-state triples appear in **failing vs passing runs of the same task** (Kulczynski2 suspiciousness plus adjustments) to attribute failures. This is an implicit within-task design. Explicitly correlational ("statistical correlations"). No prefix or branch alignment. No confounding discussion. Requires new runs. | New runs, no branching | C5, C6 (within-task contrast) | **5** |
| **Ji et al., "Tree Search for LLM Agent Reinforcement Learning" (Tree-GRPO), arXiv 2509.21240, ICLR 2026** [verified] | Tree search in which each node is a complete agent step. Shares common prefixes to save budget. Uses intra- and inter-tree group-relative advantages; intra-tree is shown to be equivalent to step-level DPO. | **Deliberate** | C1, C3 (agents) | **5** |
| **Bottou et al., "Counterfactual Reasoning and Learning Systems", JMLR 2013, arXiv 1209.2355** [verified abstract; details from memory] | Uses randomness in a deployed learning system (Bing ads) for counterfactual inference from logs, via importance sampling. This is the general "stochastic system logs = randomized experiment" principle. | Injected randomization | C2 (principle) | **5** |
| **Narita & Yata, "Algorithm as Experiment", arXiv 2104.12909, 2021–23** [verified] | Uses "algorithmic decisions as instruments for a class of stochastic and deterministic algorithms". Shows that naive estimates are selection-biased. | n/a | C2 (principle), C6 (naive is biased) | **4** |
| **Ravfogel, Svete, Snæbjarnarson, Cotterell, "Gumbel Counterfactual Generation from Language Models", arXiv 2411.07180, ICLR 2025** [verified] | Treats the LM as a structural equation model through Gumbel-max; sampling noise is the exogenous noise. Hindsight Gumbel sampling infers the noise for observed strings and generates counterfactuals. Needs model access and regeneration. No effect estimation of behaviors. | n/a | C2 (sampling noise as exogenous) | **4** |
| **Chatzi et al., "Counterfactual Token Generation in Large Language Models", arXiv 2409.17027, CLeaR 2025** [verified] | Gumbel-Max SCM for token generation, giving counterfactual generation "at almost no cost"; applied to bias detection. | n/a | C2 | **4** |
| **Hou et al., "TreeRL", arXiv 2506.11902, ACL 2025** [verified] | On-policy tree search "strategically branching from high-uncertainty intermediate steps", giving dense process rewards. | **Deliberate** | C1, C3 | **4** |
| **Dong et al., "Agentic Reinforced Policy Optimization" (ARPO), arXiv 2507.19849, 2025** [verified] | "Entropy-based adaptive rollout" that branches at uncertain steps after tool calls, plus step-wise advantage attribution. | **Deliberate** | C1, C3 (agents) | **4** |
| **Guo et al., "Segment Policy Optimization" (SPO), arXiv 2505.23564, NeurIPS 2025** [verified] | Monte Carlo segment advantages. SPO-chain resamples from cutpoints; SPO-tree uses tree-based sampling. | **Deliberate** / new samples | C3 | **4** |
| **Transluce, "Introducing Docent", 24 Mar 2025** [verified] | LLM summarize, cluster and search over agent transcripts. Offers "counterfactual experimentation": "modify and resume agents from past checkpoints". Makes no causal claims from passive data and notes summaries have "false positives". | New interventions | C5 (the intervention route) | **4** |
| TreePO (Li et al., 2508.17445), TreeRPO (Yang et al., 2506.05183), Tree-OPO (Huang et al., 2509.09284) [verified as references in TEMPO; mechanism from memory] | Heuristic or MCTS tree sampling for GRPO-style advantages. | **Deliberate** | C1, C3 | 3–4 |
| VinePPO (2410.01679), Math-Shepherd (2312.08935), OmegaPRM (2406.06592) [memory; first two cited in 2509.21154] | Monte Carlo value or process labels from **new** rollouts started at intermediate states. | **Deliberate** | C3 | 3 |
| **Kapoor et al., "Holistic Agent Leaderboard" (HAL), arXiv 2510.11977, Oct 2025** [verified] | 21,730 rollouts with "LLM-aided log inspection to uncover previously unreported behaviors". Observational findings (e.g., higher reasoning effort lowers accuracy). The abstract mentions no confounding or difficulty controls. Logs are public, so this is a candidate replication corpus. | Observational | C5, C6 (as a foil) | 3 |
| **Zhang et al., "Which Agent Causes Task Failures and When?" (Who&When), arXiv 2505.00212, 2025** [verified] | LLM-judge failure attribution: 53.5% accuracy for the agent, 14.2% for the step. | Observational | C5 (foil) | 3 |
| **Zhang et al., "AgenTracer", arXiv 2509.03312, Sep 2025** [verified] | Annotates failures "via counterfactual replay" and "programmed fault injection", then trains an 8B tracer. | New runs | C5 | 3 |
| **Majgaonkar et al., "Understanding Code Agent Behaviour: … Success and Failure Trajectories", arXiv 2511.00197, Oct 2025** [verified] | SWE-bench success vs failure analysis. **Unpaired**; "failed trajectories are consistently longer". No difficulty or confounding discussion. Reproduction is treated only anecdotally. | Observational | C6 (an example of the confounded analysis) | 3 |
| **Ballon, Algaba, Ginis, "… o3 (mini) thinks harder, not longer", arXiv 2502.15631, Sci Rep 2026** [verified] | Accuracy falls with CoT length "even when controlling for difficulty of the questions". Shows that difficulty confounding of LLM output analytics is a known concern. | Observational | C6 (partial precedent) | 3 |
| **Raindrop (raindrop.ai), product page, accessed 2026-12-09** [verified] | Agent observability. "Experiments … compare signal rates between two cohorts of existing traffic" and "do not run or replay your agent". No causal claims. | Observational cohorts | C6 (exactly the analytics being critiqued) | 3 |
| Off-policy evaluation and g-methods: Robins 1986 (g-formula, sequential ignorability); Precup et al. 2000; Dudík, Langford, Li 2011 (doubly robust OPE) [memory] | Logs from a stochastic behavior policy identify value and advantage under sequential randomization. | n/a | C2, C3 (principle) | 4 |

## Findings by attack category

1. **Sampling randomness as a natural experiment or instrument.** I found no verified paper that frames LLM decoding
   randomness in **passive multi-attempt agent logs** as a natural experiment. But each ingredient of C2 has precedent:
   - A stochastic deployed policy's logs support causal inference: Bottou 2013, the OPE literature, Narita & Yata.
   - LLM sampling noise is exogenous noise in an SCM: Gumbel-max counterfactual works (Chatzi et al. 2024/25;
     Ravfogel et al. 2024/25).
   - On-policy resampling is the principled causal intervention on a CoT: Thought Branches 2025.
   - C2 is the observational twin of Thought Branches' on-policy resampling: a natural branch point is a free on-policy
     resample. A reviewer will see C2 as standard sequential ignorability with an unlogged but ignorable propensity.
   - Residual risk: this is the category most likely to hide an unfound direct hit, because search was unavailable.
2. **Shared prefixes or branch points among existing rollouts used to estimate values or advantages.**
   **Not novel as an estimator.** Four 2025 papers mine natural branches in existing rollout groups with no new
   rollouts:
   - P2T/TEMPO: token-level prefix tree, V(child) − V(parent) at branch tokens.
   - GRPO-is-secretly-a-PRM: process-set means; shared prefixes in 99.8% of groups.
   - GiGPO: identical environment states across agent trajectories; >65% of states recur.
   - SALT: merged identical agent steps.

   TreeRL, TreePO, TreeRPO, Tree-GRPO, ARPO, SPO and Tree-OPO branch **deliberately**. VinePPO, Math-Shepherd and
   OmegaPRM use **new** rollouts. Every one of them is for **training-time credit assignment**. None makes a causal
   identification argument, aggregates by interpretable behavior class, reports inference (SEs), or targets
   analytics.
3. **Resampling-based counterfactual importance.** Thought Anchors (100 resamples per sentence), Thought Branches and
   Forking Paths (S=30 per alternate token at every index, ~1M tokens per path) are explicit, expensive,
   interventional and mostly single-prompt CoT. None reuses naturally shared prefixes; Forking Paths and Thought
   Anchors list only caching, attention masking and activation probes as cheaper alternatives. **The passive,
   zero-extra-cost route to the same on-policy estimand is a real gap they leave open.**
4. **Causal analysis of agent logs, difficulty confounding, Simpson's paradox.**
   - Agent failure-attribution work is either LLM-judge observational (Who&When, MAST [memory]) or interventional
     with new runs (AgenTracer, Docent).
   - FAMAS is the closest within-task design: repeated runs of the same task, comparing passing vs failing runs. It
     is explicitly correlational and needs new runs.
   - SE trajectory studies compare success vs failure unpaired with no difficulty control (Majgaonkar et al.).
   - Difficulty confounding is recognized in reasoning-length analysis (Ballon et al.). I found no verified prior that
     **quantifies** difficulty confounding in agent behavior analytics (inflation, re-ranking, sign flips) or shows
     that production-feasible adjustment fails.
5. **Observability products claiming causal impact.**
   - Raindrop's "Experiments" are explicitly observational cohort comparisons of existing traffic.
   - Docent gets causal evidence only by re-running from checkpoints.
   - No product I checked claims causal effect estimates from passive logs. This category was only lightly sampled
     (Raindrop, Docent, plus the Judgment thesis brief); LangSmith Insights, Braintrust, Arize, Galileo, Patronus
     Percival and Datadog were **not** checked.

## Verdict: **PARTIALLY NOVEL**

**Not novel. Do not claim these:**
- C1: natural prefix trees and branch points are common in multi-sample logs (GRPO-is-secretly-a-PRM, GiGPO, SALT).
- C3: the branch-contrast estimator of a policy-relative advantage from existing samples (P2T/TEMPO, GiGPO, SALT,
  GRPO-PRM).
- C4 for RL groups: "no extra rollouts" is the selling point of GiGPO, SALT and TEMPO.
- C2 as a principle: stochastic logging policy plus full-history conditioning gives sequential randomization.

**Residual novelty, stated precisely.** No verified prior combines all four of these:
1. A **causal identification reading** of naturally occurring exact-history branch points in **passively logged
   multi-attempt agent data**. The data are evaluation and production-style logs (pass@k, retries, replays), not only
   training groups. The reading is that the next action is as-if randomized given the full action+observation history.
2. A **design-based estimator for interpretable behavior classes**. It pools branch contrasts across nodes and tasks
   with node fixed effects and task-clustered inference, giving the on-policy, policy-relative effect of a decision
   such as "write a repro script next" rather than a per-token or per-step training signal.
3. Its use as an **observability / behavior-analytics instrument**, including mechanism decomposition on the same
   branch design (context overflow, steps, syntax-error edits).
4. An empirical demonstration on a public SWE-agent corpus with three parts:
   - Dashboard-style observational behavior analytics are inflated by task-difficulty confounding (median within/naive
     ratio ~0.44).
   - They re-rank behaviors and can flip sign; reproduce-first looks harmless observationally (+1.1pp) but is −9pp
     on-policy at branch points.
   - Production-feasible adjustments (text buckets, prognostic difficulty scores) do not repair this.

A secondary technical point is potentially novel and worth owning. For identification the conditioning set must be
the **exact full history**:
- GiGPO's current-state matching conditions on too little for a history-dependent LLM policy, so as a causal
  estimator it is biased.
- SALT's h=3 window has the same problem.
- TEMPO uses exact prefixes, but only for single-turn text.

Showing and quantifying that bias would turn "relabeling" into a methodological contribution.

## How a hostile reviewer will attack it

- "This is GiGPO/TEMPO step-level advantage relabeled as a natural experiment, and the identification is textbook
  sequential ignorability." **Mitigation:** cite those works up front and claim the repurposing plus validation (see
  framing below).
- **Not one policy across attempts.** Divergence is sampling-driven only if every attempt reaching a node comes from
  the same policy: same model weights, system prompt, decoding parameters, and scaffold version. Examples where this
  fails:
  - Retries that include feedback from a previous failed attempt (Reflexion-style) are a different policy or history.
  - Best-of-n run at mixed temperatures.
  - RL groups pooled across iterations.
  - API models with hidden reasoning tokens: the "observable history" is not the full history.
  - Provider-side nondeterminism (batching, MoE routing) is benign. Model-version drift is not.
- **Pilot-specific check (done for this note).** The pilot's `ctx` key in `prefix_tree_stats.py` and
  `branchpoint_effects.py` is `instance_id|issue_h|sys_h`. The code comment says model is included, but the code
  leaves `model_name` out. With that key, **13.7% of the 6,352 branch nodes mix models** (8B/70B/405B), and those
  divergences are not sampling-driven.
  - Re-estimating with `model_name` in the key (6,433 nodes) barely changes the headline estimates:

    | Action class | Model in key | Pilot |
    |---|---|---|
    | create_repro | −8.7pp, z −6.6 | −8.9 |
    | search | +3.2pp, z +5.0 | +3.4 |
    | navigate | +2.2pp, z +2.3 | +1.9 |

  - So the result is robust, but the code should be fixed.
  - The `nebius/SWE-agent-trajectories` dataset card **does not document temperature or decoding settings**.
    Unlogged temperature heterogeneity would be a hidden confounder at nodes, because higher temperature makes both
    exotic branches and failure more likely. Check the provenance, e.g. Nebius's "Leveraging training and search for
    better software engineering agents" post.
- **Bundled treatment.** The "action" is sampled jointly with its reasoning text, which stays in context downstream.
  The estimand is the effect of the on-policy (reasoning, action) bundle that falls in class A, followed by
  continuing on-policy. It is not the effect of forcing A; Thought Branches shows forced and resampled effects
  differ. Say so explicitly.
- **Weighting and external validity.**
  - Node-FE OLS is a variance-weighted average of node-level effects, not an ATE over nodes. Report alternative
    weightings.
  - Branch nodes are mostly at depth ≤5, so the effects are local to early decisions.
  - Testing 9 action classes needs a multiplicity correction.

## Suggested framing to stay clearly novel

1. **Position the work as repurposing plus validation, not as a new estimator.** For example: "RL credit-assignment
   methods (GiGPO, SALT, TEMPO) already exploit naturally shared prefixes in rollout groups. We show the same
   structure in ordinary passive agent logs identifies on-policy causal effects of agent decisions. We state when it
   does and does not. We show it overturns standard observational agent analytics." A working title: *"Free natural
   experiments in agent logs: on-policy causal effects of agent behaviors from pass@k data."*
2. **Run the validation experiment no prior work has.** On a subset of nodes, run explicit on-policy resampling in
   the style of Thought Branches/Anchors as ground truth. Show that the passive branch estimates match it, while the
   naive and task-FE estimates do not. This is the single strongest novelty shield.
3. **Make conditioning-set bias a contribution.** Compare exact-history matching against GiGPO-style state-only and
   SALT-style window matching (h=1..k) as causal estimators. Quantify the bias, plus the bias from pooling across
   models or temperatures, which the pilot bug makes a natural example of.
4. **Formalize identification and diagnostics.**
   - State the assumptions: same policy within a tree, the logged history equals the policy's full input, and a
     deterministic or recorded environment.
   - Add falsification tests: placebo outcomes, a branch-label shuffle, and model/config balance at nodes.
   - Where logprobs exist, add an IPS or doubly-robust comparison.
5. **Generalize and make it actionable.**
   - Replicate on 2–3 more public multi-attempt corpora: HAL logs, OpenHands or SWE-smith trajectories, τ-bench.
   - Give a data-collection rule for observability: what fraction of production tasks to duplicate, with what k, and
     the resulting power. Optionally add fork-at-decision-point logging.
   - Present the failure of production-feasible adjustment (§2 of the pilot) as the reason passive multi-attempt
     designs are needed.
6. **Name the estimand honestly** as an on-policy, policy-relative advantage, and connect it to the decision it
   supports: whether to steer the agent away from behavior X at decision h.

## Follow-up searches to run when the search budget allows

These would close the coverage gaps in categories (1) and (5):
- "natural experiment" LLM sampling / decoding randomness causal
- "as-if random" OR "quasi-experiment" LLM agent trajectories
- "instrumental variable" temperature OR seed LLM
- GiGPO follow-ups that match on history (e.g., hierarchical or history-consistent step grouping, 2025–26)
- "prefix tree" pass@k / best-of-n analysis of behaviors
- agent consistency or divergence across repeated runs, "first divergence step"
- Simpson's paradox agent evaluation / failure analysis; "task difficulty" confounding agent trajectories
- vendors: LangSmith Insights, Braintrust Loop/Topics, Arize Alyx, Galileo Insights, Patronus Percival, Datadog LLM
  Observability, Lucidic, Atla, each with "causal" or "impact on success"
- "behavior" × "success" within-task / fixed effects on SWE-bench trajectories (e.g., reproduction-test effect
  studies)

## Sources (fetched 2026-12-09)

- https://arxiv.org/abs/2509.18314 and https://arxiv.org/html/2509.18314 (P2T/TEMPO)
- https://arxiv.org/abs/2505.10978 and https://arxiv.org/html/2505.10978 (GiGPO)
- https://arxiv.org/abs/2509.21154 and https://arxiv.org/html/2509.21154 (GRPO is Secretly a PRM)
- https://arxiv.org/abs/2510.20022 and https://arxiv.org/html/2510.20022 (SALT)
- https://arxiv.org/abs/2510.27484 and https://arxiv.org/html/2510.27484 (Thought Branches)
- https://arxiv.org/abs/2506.19143 and https://arxiv.org/html/2506.19143 (Thought Anchors)
- https://arxiv.org/abs/2412.07961 and https://arxiv.org/html/2412.07961 (Forking Paths)
- https://arxiv.org/abs/2509.13782 and https://arxiv.org/html/2509.13782 (FAMAS)
- https://arxiv.org/abs/2509.21240 (Tree-GRPO); https://arxiv.org/abs/2506.11902 (TreeRL);
  https://arxiv.org/abs/2507.19849 (ARPO); https://arxiv.org/abs/2505.23564 (SPO)
- https://arxiv.org/abs/1209.2355 (Bottou et al.); https://arxiv.org/abs/2104.12909 (Narita & Yata)
- https://arxiv.org/abs/2411.07180 (Gumbel counterfactuals); https://arxiv.org/abs/2409.17027 (counterfactual tokens)
- https://arxiv.org/abs/2510.11977 (HAL); https://arxiv.org/abs/2505.00212 (Who&When);
  https://arxiv.org/abs/2509.03312 (AgenTracer); https://arxiv.org/abs/2511.00197 and
  https://arxiv.org/html/2511.00197 (code-agent trajectories); https://arxiv.org/abs/2502.15631 (Ballon et al.)
- https://transluce.org/introducing-docent (Docent); https://www.raindrop.ai/ (Raindrop)
- https://huggingface.co/datasets/nebius/SWE-agent-trajectories (dataset card)
- Robustness check script: /tmp/claude-0/s/241455202046/scratchpad/model_mix_check.py, run with
  /home/user/venv/bin/python
