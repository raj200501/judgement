# Claims audit, wave 2 (sections 1, 3.2, 5.4, 7, 9-11)

Line numbers refer to the report snapshot the auditors read: REPORT.md at commit 325a581
(`git show 325a581:REPORT.md`).

One auditor per section checked every claim against committed files and returned the claims it could not verify
(MISMATCH, UNSOURCED or OVERSTATED). An independent verifier then tried to refute each flag. Upheld flags were
fixed in REPORT.md; rejected flags were left as written.

| Section | Claims checked | Flagged | Upheld |
|---|---|---|---|
| 1. Why this matters for Judgment Labs | 24 | 5 | 4 |
| 3.2 Exp 4: how much of a realistic dashboard is leakage? (Haiku and Opus tables) | 62 | 3 | 2 |
| 5.4 Exp 3: do outcome-blind judges pick the causally better action? | 31 | 4 | 3 |
| 7. What this means for Judgment's pipeline | 24 | 6 | 6 |
| 9. Reproducibility and audit trail, and 10. Novelty and related work | 48 | 7 | 7 |
| 11. Limitations | 20 | 4 | 1 |
| **Total** | **209** | **29** | **23** |

## 1. Why this matters for Judgment Labs

- **UPHELD** (OVERSTATED, major): "already contains the controls needed to catch all three, with no labels and no extra rollouts"
  - Source: Report §11 Limitations (lines ~600-602); §5.3 (Exp 5); research/notes/redteam_interpretation.md lines ~476-478; experiments/replication_openhands (PREREG / §5.3)
  - Auditor: Nothing was run on production data. All evidence comes from two public SWE benchmark datasets with many repeated runs per task (Llama: 74,277 runs on 3,387 tasks; Qwen: about 10.6 runs per task). Twin and judge experiments use one agent family. For the stronger agent the pre-registered branch-point replication was 'untestable' (0-1 create_repro-vs-search nodes against 394), and the report says 'free experiments are only as rich as the agent's uncertainty'. The red team lists '2024 Llama SWE-agent runs with hidden tests', unlike customers' support and ops agents, as the least compelling part.
  - Verifier: The REPORT.md line 107-108 sentence says production data "already contains the controls needed to catch all three". No committed source shows this, and several committed sources contradict or limit it.
(1) No production data was analyzed. §11 Limitations lists only two public SWE datasets and one agent family for the twin and judge experiments.
(2) experiments/replication_openhands/RESULTS.md lines 42-43, quoted in REPORT.md line 472, says "Free experiments are only as rich as the agent's uncertainty. Strong agents branch rarely after identical histories." The branch-point replication on the stronger agent had almost no exact-history nodes.
(3) research/notes/r4_lit_failure_discovery.md line 166 describes production as a setting "where tasks rarely repeat" and notes "All existing evidence is from benchmarks." Line 189 of the same file only lists within-task structure that production *has* (retries, regenerations, A/B arms). It does not show that this structure is enough to catch all three failure points.
(4) research/notes/redteam_interpretation.md lines ~365 and ~472 support only something narrower: prefix twins are "exposed for free by TrajectoryStore content hashing". That supports the mechanism, not the claim that production data contains enough twins and branch points. Lines ~476-478 list "2024 Llama SWE-agent runs with hidden tests" as least compelling, because customers run support and ops agents.
(5) research/notes/novelty_hindsight_exchange_rates.md line 206 describe
  - Fix: can expose the twins and branch points needed to test all three, with no labels and no extra rollouts, whenever the logs hold repeated runs of the same task. We showed this on public SWE-agent benchmark datasets. How many such controls real production traffic contains is untested, especially for strong agents, which branch less.

- **UPHELD** (OVERSTATED, major): "Within-task fixed effects remove none of these: the leak is within-pair, and exposure and stopping vary within task"
  - Source: Report §4.1-4.2; experiments/provable_nulls/RESULTS.md lines 24 and 40; experiments/immortal/RESULTS.md
  - Auditor: For Llama-70B, within-task FE still flags the coin-flip placebo (200/200) and 6 of 8 provable nulls, but it shrinks them (placebo −7.3 → −2.1 pp; median null |effect| 16.3 → 4.7 pp). In the pre-registered frontier replication (32 configs, 16,408 runs), within config × task FE flags 0 of 9 provable nulls (P5 'failed'). So 'remove none' holds for one agent family, not in general.
  - Verifier: The flag is correct. I found no committed source that supports "remove none" as a general statement.

What supports the claim, but only for Llama-70B:
- experiments/immortal/RESULTS.md, TL;DR line 9: with within-task FE the coin-flip placebo is still flagged in 200/200 draws, but the effect shrinks from −7.3 to −2.09 pp.
- experiments/provable_nulls/RESULTS.md lines 18 and 81-84: 6 of 8 nulls are still flagged under task FE, and the median null |β| shrinks from 16.3 to 4.71 pp. Report §4.1 table and the §4.2 Llama table say the same.
So for Llama, within-task FE shrinks all three problems and removes none of them.

What contradicts it, for the frontier agents:
- provable_nulls/RESULTS.md, §3 table (lines 129-147), plus lines 23-27 and 40. With config FE only, 3/9 nulls are flagged: post_search −10.5 (z −3.6), read_ge3 −8.9 (z −3.5), post_view −5.9 (z −3.2). Adding within-cell task FE (config×task FE) flags 0/9, and the median null |β| falls to 0.57 pp. P5 is marked "failed".
- So for these agents, within-task FE took the reverse-causation false drivers below the bar. That is the opposite of "remove none".
- The report itself says so in TL;DR item 4 ("For frontier agents the within-task effects are small: 0 of 9 flagged") and in §4.2.
- RESULTS.md line 252 supports only the narrower reading "within-cell NC effects are small for frontier agents". It warns against "immune" only for the config-FE dashboard view, not for within-task FE.
- The immortal-steps result was measured onl
  - Fix: For the Llama agent, within-task fixed effects shrink these but remove none of them (the leak is within-pair, and exposure and stopping vary within task); for frontier agents, within config×task the provable-null effects were small (0 of 9 flagged, against 3 of 9 with config effects only)

- **UPHELD** (MISMATCH, minor): "Production data, stored the way Judgment's TrajectoryStore stores it (prefix-deduplicated
trees)"
  - Source: research/notes/r2_judgment_product_hiring_investors.md lines 24-25, 31
  - Auditor: TrajectoryStore 'content-hashes items (message, tool call, tool result) and stores each once. Each LLM call keeps an ordered hash list.' It is productized as 'Conversations' with one context window per conversation. No source describes it as storing prefix trees or deduplicating across runs.
  - Verifier: The cited source, research/notes/r2_judgment_product_hiring_investors.md lines 24-31, says TrajectoryStore "content-hashes items (message, tool call, tool result) and stores each once. Each LLM call keeps an ordered hash list". It also says it is productized as "Conversations", with "one context window per conversation, items deduplicated". That source never says "prefix", "tree" or cross-run deduplication. I found no other committed source that does either:
- research/00_judgment_labs_thesis.md:50 says only "dedup of resent chat history".
- research/notes/redteam_interpretation.md:365 and :472 say "prefix twins are exposed for free by TrajectoryStore content hashing". That is our own inference about what content hashing allows, not a description of how the store works.
- ideas/INDEX.md:175 and :313 describe a "hash-prefix join" and "per-call context lists". These are our proposals, and they also point to ordered hash lists, not trees.
- The only "prefix trees" in the repo is research/notes/novelty_hindsight_exchange_rates.md:181, which is about an unrelated RL paper (P2T/TEMPO).
- REPORT.md:107 and :518 repeat the claim with no source.
So "prefix-deduplicated trees" misdescribes the published design: hashed items plus ordered per-call hash lists. That runs which share a prefix share the same hash sequence follows from the design, but it is our inference, not something Judgment states. The flag holds as a minor mismatch.
  - Fix: Production data, stored the way Judgment's TrajectoryStore stores it (content-hashed items, with each LLM call's input kept as an ordered list of hashes, so runs that share an identical prefix share the same hash sequence; the cross-run twin join is our inference)

- **Rejected** (OVERSTATED, minor): "Session scoring
runs "after inactivity", so it is **outcome-aware by default**"
  - Source: research/notes/novelty_hindsight_exchange_rates.md line 42; research/notes/r2_judgment_product_hiring_investors.md line 90; research/notes/redteam_interpretation.md line 212
  - Auditor: Docs: 'By default a judge evaluates individual traces.' Session scoring triggers 'After inactivity / After new traces / Either'. The red team rates session scoring as between 'none' and 'explicit' outcome exposure: the ending is in the trace but 'often salient, rarely authoritative'. The novelty note bases 'outcome-aware by default' on end-state-outcome buckets and on judges that see whole sessions, not on the inactivity trigger alone.
  - Verifier: Committed sources support both parts of the sentence as written. (1) "Outcome-aware by default": the report cites research/notes/novelty_hindsight_exchange_rates.md, and that note says it twice, at line 46 ("The pipeline is outcome-aware by default ... session and Issues judges see whole sessions") and at line 327 ("Judgment's docs show that session scoring and the Issues agent are outcome-aware by default"). Line 327 applies the phrase to session scoring specifically, which is what the report says. (2) Runs "after inactivity": research/notes/redteam_interpretation.md line 212 describes the feature as "Session scoring (fires after inactivity)" and says "The ending is in the trace (user reaction, errors, CI)". Line 455 of the same note says "session scoring that waits for inactivity". "After inactivity" is also the first trigger option quoted from the docs at novelty note line 42. The auditor's nuances are accurate. The docs list three triggers ("After inactivity / After new traces / Either"), and r2_judgment_product_hiring_investors.md line 90 gives "after inactivity or N traces". The red team rates the ending as "often salient, rarely authoritative". But "outcome-aware" means the ending is in view, which is what the red team note describes. It does not claim the ending is authoritative. Leaving out the other trigger options is a minor simplification that the committed notes make themselves. So the sentence matches its committed sources and is not an overstatement of them.

- **UPHELD** (UNSOURCED, minor): "a standard rubric item (reproduce first) is causally negative for one agent"
  - Source: Report §5.2; research/notes/novelty_hindsight_exchange_rates.md lines 195 and 317
  - Auditor: Reproduce-first is the SWE-agent harness prompt's instruction ('Always start by trying to replicate the bug'). SWE-Doctor and SWE-Ladder treat reproduction as helpful. The note proposes adding rubric judges that reward 'reproduce first' as future work. No committed source shows it is a standard rubric item, and no rubric was tested.
  - Verifier: I found no committed source showing that "reproduce first" is a standard rubric item, and no rubric containing it was tested. The causal-negative part of the claim is supported. What lacks a source is the label "standard rubric item".

What the committed sources say:
- **The cited note**, research/notes/novelty_hindsight_exchange_rates.md:
  - Line 195: SWE-Doctor and SWE-Ladder treat reproduction as helpful.
  - Line 317: adding rubric judges that "explicitly reward 'reproduce first'" is proposed as future work, not done.
- **REPORT.md §5.2** (lines 437-452) gives the only stated basis for the behaviour: "The harness prompt tells the agent to reproduce the bug first ('Always start by trying to replicate the bug')." That is the agent's own system prompt, not a rubric.

Other files I checked that might have supported the claim:
- **README.md:27** says "a prompt-endorsed rubric item". This repeats the report's framing rather than sourcing it, and "prompt-endorsed" again points to the harness prompt.
- **ideas/gen_rl.json:4-23** ("the scaffold's textbook 'reproduce the bug first' move", "scaffold rubric", and a guess that rubric process rewards such as SWE-PRM and SWE-TRACE encode "such norms (e.g., reproduce first)"). This is an unverified idea pitch. The research note on SWE-PRM (research/notes/r5_lit_long_horizon_judges.md:42) describes it as guided by an error taxonomy and does not mention reproduction.
- **ideas/gen_discovery.json:103** ("the rules are global ('reproduce th
  - Fix: a widely recommended practice (reproduce first, which the agent's own prompt instructs) is causally negative at create_repro-vs-search decision nodes for one agent (Llama-3.1-70B SWE-agent)

## 3.2 Exp 4: how much of a realistic dashboard is leakage? (Haiku and Opus tables)

- **UPHELD** (OVERSTATED, major): "Opus leaks less in share, because its prefix labels carry more real signal."
  - Source: experiments/dashboard/results/auc_haiku.csv and auc_opus.csv (q1_quality, q3_on_track rows); summary_haiku.md / summary_opus.md main tables; analyze_dashboard.py has no between-judge comparison
  - Auditor: Leakage shares are Haiku 0.32 [0.09, 0.57] vs Opus 0.17 [0.05, 0.30] for quality, and Haiku 0.45 [0.12, 0.78] vs Opus 0.32 [0.10, 0.58] for on-track. The intervals overlap heavily, and no committed analysis tests the difference between judges, although both judges labeled the same 150 runs, so a paired bootstrap was possible. The 'because' is also only part of the story. Opus's absolute A − C gap is smaller too (+0.056 vs +0.092 for quality), so the lower share does not come only from a higher as-of AUROC (0.774 vs 0.695). The pre-registration (PREREG.md) has no judge-comparison hypothesis.
  - Verifier: The cited numbers match the committed files. In experiments/dashboard/results/auc_haiku.csv and auc_opus.csv, the quality leakage share is Haiku 0.320 [0.093, 0.566] vs Opus 0.169 [0.046, 0.303]. For on-track it is Haiku 0.455 [0.117, 0.784] vs Opus 0.323 [0.102, 0.578]. The A − C gap is +0.092 (Haiku) vs +0.056 (Opus) for quality and +0.100 vs +0.067 for on-track. The as-of AUROC C is 0.695 vs 0.774 for quality and 0.620 vs 0.640 for on-track.

experiments/dashboard/analyze_dashboard.py analyzes each judge separately and never compares the two. experiments/dashboard/PREREG.md lists both judges but states only hypotheses E1-E4, none of which compares judges.

The only other committed text with the same idea is REPORT.md line 209 (the report itself) and line 512 ("a sixth to a third for Opus"), and neither is a source. research/notes/redteam_methods.md §1.5 says "Opus leakage looks smaller", but it is about Exp 1 twin pairs, not Exp 4.

I also ran a scratch paired bootstrap (2000 resamples) on the committed labels_haiku.csv and labels_opus.csv, using the same 150 runs. The Haiku − Opus share difference has a 95% CI of [−0.08, +0.39] for quality (P≤0 = 0.10) and [−0.24, +0.45] for on-track (P≤0 = 0.23). The difference in A − C gaps also has CIs that span 0: [−0.04, +0.11] for quality and [−0.05, +0.11] for on-track. So the claim that Opus leaks less is not established.

The causal "because" is also unsupported. The share is lower partly because Opus's numerator (A − C) is small
  - Fix: Opus's point-estimate leakage shares are lower than Haiku's (0.17 vs 0.32 for quality, 0.32 vs 0.45 for on-track). The CIs overlap, and no committed analysis tests the difference between judges. Its absolute A − C gap is also smaller (+0.056 vs +0.092 for quality), so the lower share does not come only from better as-of labels. A post-hoc reading is that its prefix labels carry more real signal.

- **Rejected** (OVERSTATED, minor): "Disclosure inflates it by about a third to a half of its above-chance discrimination."
  - Source: experiments/dashboard/PREREG.md, 'Caveat registered in advance' and E3; summary_haiku.md main table
  - Auditor: The leakage share is (A − C)/(A − 0.5). A differs from C in two ways: it shows the outcome, and it shows the later steps. The pre-registration warns that for Q3 'part of A − C may be legitimate information rather than bias', and it defines the disclosure-only channel as A vs B (E3). For Haiku, B ≈ C, so the conclusion roughly holds: A − B is 0.099 for quality and 0.087 for on-track, i.e. 0.35 and 0.39 of above-chance discrimination. The values 0.32 and 0.45 are, however, A − C shares, not disclosure-only shares. This also applies only to Haiku. For Opus, A − B is only 0.024 for quality and 0.040 for on-track.
  - Verifier: Committed sources support the sentence as written, so I don't uphold the flag.

(1) experiments/dashboard/PREREG.md, under "Question", says the experiment estimates "what share of a realistic dashboard's 'early-behavior → outcome' signal comes from the judge seeing the outcome". E2 defines that share as (AUROC_A − AUROC_C)/(AUROC_A − 0.5). So the pre-registration itself calls the A − C share the outcome-disclosure share. The report uses the term the same way.

(2) experiments/dashboard/results/summary_haiku.md and auc_haiku.csv give A − C shares of 0.32 for q1_quality and 0.45 for q3_on_track. That is "about a third to a half".

(3) Even with the auditor's stricter disclosure-only measure (A − B), the Haiku numbers in that file give 0.099/0.287 = 0.35 and 0.087/0.220 = 0.39. Both still fall within "a third to a half". The auditor admits "the conclusion roughly holds".

(4) The auditor's Q3 caveat doesn't bite here. The summary file's E3 table shows B − C ≈ 0 for Haiku: −0.007 for quality and +0.013 for on-track. So seeing the later steps adds nothing, and the A − C gap is essentially the outcome statement. The pre-registered caveat also says that "for any label used as an explanatory variable for the outcome, the whole A − C gap is contamination either way".

(5) Scope: the sentence sits in the Haiku block, right under the Haiku table and its Haiku as-of numbers. The Opus results appear separately below with their own lower shares, 0.17 and 0.32, and the line "Opus leaks less

- **UPHELD** (UNSOURCED, minor): "Exp 4 was not powered to detect
  an implicit effect of the size Exp 6 then found (§3.3)"
  - Source: experiments/dashboard/PREREG.md (no power analysis); experiments/implicit/results/summary_haiku.md P1
  - Auditor: No committed file contains a power analysis for Exp 4's B − C contrast. Exp 6's effect is a within-pair mean label difference on the label scale (q1 +0.189, q3 +0.094), not an AUROC difference, so no source maps it onto Exp 4's B − C AUROC CIs (Haiku quality [−0.077, +0.060]). The PREREG lists E3 only as exploratory. The caution is reasonable, but the specific power claim has no source.
  - Verifier: I could not refute the flag. I searched every committed file in the repository for power-related terms (power, powered, underpowered, MDE, minimum detectable). No file contains a power analysis or power statement for Exp 4 or its E3 contrast.

- experiments/dashboard/PREREG.md lines 37-38 lists E3 only as exploratory ("B lies between A and C"). It has no sample-size justification and no power target.
- experiments/dashboard/results/summary_haiku.md and summary_opus.md report the B − C CIs and nothing about power.
- The only committed power figure belongs to a different experiment. research/notes/redteam_methods.md 1.1 (repeated in experiments/implicit/PREREG.md line 9) says about 480 pairs are needed to detect +0.108 in Exp 1's paired label difference. That says nothing about Exp 4's 150 unpaired runs.
- Exp 6's effect is a mean within-pair label difference (experiments/implicit/results/summary_haiku.md P1). No committed file converts it into an AUROC B − C difference.
- The only other place the sentence appears is REPORT.md line 199, which is the report's own text, not a source.

So the caution in the sentence is reasonable, but the specific claim that Exp 4 "was not powered to detect" an effect of Exp 6's size has no source. What the committed results do support is that E3 was exploratory and that its CIs are wide: Haiku quality [−0.077, +0.060], on-track [−0.062, +0.086], roughly ±0.07 AUROC. Those CIs do not exclude an implicit effect. The flag is correct, and minor is th
  - Fix: E3 was exploratory, with no power analysis, and its CIs are wide (about ±0.07 AUROC); they do not rule out an implicit effect like the one Exp 6 then found (§3.3)

## 5.4 Exp 3: do outcome-blind judges pick the causally better action?

- **Rejected** (OVERSTATED, major): "### 5.4 Exp 3: do outcome-blind judges pick the causally better action? (pre-registered in experiments/decisions/PREREG.md)"
  - Source: experiments/decisions/PREREG.md (Hypotheses; Deviations: '(none yet)'); experiments/CORRECTIONS.md Exp 3 'Changes' table, rows 1-3; summary_haiku.md / summary_opus.md 'Corrected analysis' intro
  - Auditor: Only D1 and D2 are confirmatory hypotheses. D3 (overall correlation) and D4 are pre-registered as exploratory. The ground truth in the table (leave-representative-out rates), the precision weighting of chosen-minus-rejected, the depth split, and the class-balanced option-A rate (linear probability model with contrast fixed effects) are all post-hoc changes requested by the methods red team (CORRECTIONS.md changes 1-3). The PREREG lists no deviations.
  - Verifier: The heading says only that Exp 3 was pre-registered in experiments/decisions/PREREG.md, and that is true.

- **Pre-registration came first.** PREREG.md says it was "Committed before any judge label was collected". Git agrees: the PREREG was committed in 4919fa2 at 02:29:11 on 2026-12-09. The first Exp 3 labels came in e83cc67 (Haiku, 02:35) and a98324f (Opus, 02:49).
- **The PREREG fixes the design the section describes.** It sets up to 75 nodes per contrast across the same 4 contrasts, seed 20261210, and items made of the shared history plus two sibling actions with their reasoning. It also fixes the Opus and Haiku judges, the precision weights w = 1/(1/n_A + 1/n_B), the task-cluster bootstrap, and hypotheses D1 to D4.
- **The heading follows the report's own convention.** Other experiment sections use the same tag even where red-team corrections came later. Section 3.1 (Exp 1) is one example; CORRECTIONS.md changes 1-12 apply to it.
- **The body already separates what was pre-registered.** It names only D1 and D2 as the pre-registered result ("Pre-registered D1 and D2 ... are refuted"). It also credits the leave-representative-out ground truth to the red team ("The red team found that including it inflates alignment").

The auditor's underlying facts are right. CORRECTIONS.md Exp 3 changes 1-3 are post-hoc: the leave-representative-out ground truth, the depth split, the class-balanced option-A rate, and precision weighting applied beyond D3. D3 and D4 are exploratory, and t

- **UPHELD** (OVERSTATED, major): "**Lesson:** validate judges against natural experiments, not against agreement."
  - Source: research/notes/novelty_hindsight_exchange_rates.md lines 208 and 276
  - Auditor: "'agreement-based validation ranks judges backwards' has not been shown for a real judge." Exp 3 never compared agreement-based validation with natural-experiment validation, and the judge tested agreed with the natural experiments (+0.20).
  - Verifier: I could not find any committed source that supports "validate judges against natural experiments, not against agreement" as a conclusion drawn from Exp 3.
- research/notes/novelty_hindsight_exchange_rates.md line 208 says: "'agreement-based validation ranks judges backwards' has not been shown for a real judge." Line 276 says the headline "is not shown. The one real judge tested (Haiku, Exp 3) agreed with the natural experiments (+0.20)." The same note lists "Agreement is not validity" as prior work (not novel), and line 207 calls natural-experiment validity a metric "set against agreement".
- experiments/decisions/PREREG.md and results/summary_haiku.md / summary_opus.md never compare agreement-based validation (with human labels or other judges) with natural-experiment validation. Exp 3 measured only alignment with branch-point ground truth.
- No file in experiments/, ideas/ or research/ runs that comparison. The only hits for "against agreement" are the note above and REPORT.md itself (line 494, the claim under review).
- REPORT.md also works against "not against agreement". Line 76 proposes a "causal-validity column next to judge agreement", and line 533 says "next to agreement". So elsewhere the report treats the natural-experiment check as a complement to agreement, not a replacement.
- The nearest support is REPORT.md line 99: agreement-based validation "cannot tell whether a rewarded behavior causes success". That is a conceptual point attributed to prior work, not som
  - Fix: **Lesson:** natural experiments give a label-free causal check on judges, to report next to agreement. Agreement alone cannot show whether a judge picks the causally better action. Exp 3 did not compare this check with agreement-based validation.

- **UPHELD** (OVERSTATED, minor): "Judges' causal skill is weak and concentrated in one contrast"
  - Source: research/notes/redteam_methods.md section 3.4; summary_*.md 'Scope (red-team 3.4)'; labels_haiku.csv column model
  - Auditor: 226/300 nodes are at depth 0, and the create_repro contrasts are essentially all depth 0. Red team 3.4: 'Title and claims should say first-action choice.' In labels_*.csv, 294/300 nodes come from one agent (swe-agent-llama-70b). The section states judges' causal skill in general terms, with no limit to one agent or to first actions.
  - Verifier: I checked every fact the flag relies on, and each one holds.
- research/notes/redteam_methods.md section 3.4 [MAJOR] says: "226/300 sampled nodes are at depth 0. In the eligible pool, 100% of create_repro|search nodes are at depth 0." Its fix reads: "Title and claims should say 'first-action choice'."
- experiments/decisions/results/summary_haiku.md line 64 says: "Scope (red-team 3.4): most nodes are first actions, and create_repro contrasts are essentially all at depth 0." Its Table 1 shows the all-contrast gain is +4.6 pp at depth 0 but +1.8 [-2.7, +6.5] at depth >0. It also shows create_repro|search has 74 of its 75 nodes at depth 0.
- In labels_haiku.csv and labels_opus.csv, the model column counts are swe-agent-llama-70b 294, swe-agent-llama-8b 5 and swe-agent-llama-405b 1. Both files have 226/300 nodes at depth 0.

I looked for a committed source or report text that would support the sentence as written, with no scope, and found none.
- Section 5.4 of the report never names the agent. It says only "300 decision nodes across 4 contrasts."
- The Limitations section, around lines 600-613, does say "one agent family for the twin and judge experiments (Llama-3.1 SWE-agent)". It also says the natural-experiment effects are "mostly first actions."
- Those caveats are generic and sit far from the claim. They name the agent family, not the single agent (Llama-70B) behind 294/300 nodes. They also never limit the judge-skill claim itself to first actions, which is what the red tea
  - Fix: For one agent (SWE-agent with Llama-3.1-70B, 294/300 nodes) and mostly for the first action (226/300 nodes at depth 0), judges' causal skill is weak and concentrated in one contrast

- **UPHELD** (OVERSTATED, minor): "and their preferences do not track the branch difference"
  - Source: summary_haiku.md / summary_opus.md Table 1, row 'all contrasts | >0'; CORRECTIONS.md line 159
  - Auditor: D3 at depth > 0 is −0.01 [−0.23, +0.20] for Haiku and −0.04 [−0.26, +0.17] for Opus (n=74, 41% uninformative). The upper bounds cover Haiku's overall r = +0.16. CORRECTIONS.md says 'no alignment', but the data show only no detectable tracking, with wide CIs.
  - Verifier: I checked the numbers and they match the flag. In experiments/decisions/results/summary_haiku.md and summary_opus.md, the Corrected analysis table, row "all contrasts | >0" (line 72), gives n = 74, 41% uninformative, and D3 r = -0.01 [-0.23, +0.20] for Haiku and -0.04 [-0.26, +0.17] for Opus. Line 58 of each file gives the unrounded values: -0.009 [-0.227, +0.196] and -0.036 [-0.256, +0.168]. Chosen-minus-rejected at depth > 0 is also null with wide intervals: +1.8 [-2.7, +6.5] pp for Haiku and -0.7 [-5.3, +4.0] pp for Opus. Both D3 upper bounds cover Haiku's overall r of +0.159 and Opus's overall +0.112. The data therefore rule out strong tracking but not weak tracking on the scale of the overall effect.

I looked for a committed source that would support the claim as written. The only one is experiments/CORRECTIONS.md line 159: "At depth > 0 there is no alignment for either judge". That line is the project's own reading of these same intervals, not separate evidence. It makes the same absence-from-a-null leap, and no equivalence margin anywhere backs it. git grep finds no other support; REPORT.md line 493 is the report repeating the claim. The repo's earlier audit, experiments/audit/CLAIMS_AUDIT_wave1.md lines 181-182, set the standard for this case. There, "unchanged" with a wide CI was judged overstated and rewritten as "no detectable change". The same standard applies here. The flag holds as a minor overstatement.
  - Fix: and their preferences show no detectable tracking of the branch difference (r ≈ 0, CIs up to about +0.2; n = 74)

## 7. What this means for Judgment's pipeline

- **UPHELD** (OVERSTATED, major): "MCP `readOnlyHint` and `destructiveHint` give provable nulls for free: reads after the last write cannot change the result."
  - Source: experiments/provable_nulls/RESULTS.md line 257 (and caveat 2, ~lines 238-242); report §4.2
  - Auditor: The study used its own conservative read/write classifier for shell commands and scaffold tools, and argues nullness holds because misclassification can only move the last-write point later. MCP annotations were never used or tested. RESULTS says only that they 'could supply the read/write classes directly'. The nullness also depends on the SWE-specific fact that hidden tests grade only the final patch (99.5% identity check). MCP annotations are self-declared hints, so a tool wrongly marked read-only breaks the conservative-direction argument. In production, where the outcome may depend on the final message or on external state, 'cannot change the result' need not hold.
  - Verifier: I upheld the flag. No committed file supports the claim as written.

**The only result file is RESULTS.md.** In /home/user/judgement/experiments/provable_nulls/RESULTS.md, caveat 7 (lines 254-258) says only that tool annotations such as MCP's readOnlyHint/destructiveHint "could supply the read/write classes directly". That is a suggestion; MCP annotations were never used or tested.

**What "provable" actually rests on.** Caveat 2 (lines 239-242) gives two conditions:
- A1: identical final patches get identical hidden-test results. This held in 99.48% of Llama groups and 100% of frontier groups (lines 12, 42, 63-68).
- A sound read-only classifier, built by the study for shell commands and each scaffold's tools. The nullness argument works only because errors are conservative: wrongly calling something a write moves the last-write point later.

A tool wrongly marked readOnlyHint=true errs the other way, so that argument does not cover self-declared annotations. RESULTS also names a remaining hole: background processes that keep writing after the last write.

**Report §4.2 agrees.** REPORT.md lines 342-354 base the null on "a conservative read/write classifier for shell commands and each scaffold's tools". They also tie "cannot change the result" to the SWE fact that the hidden-test result depends only on the task and the final patch. Nothing there extends this to MCP or to production outcomes.

**Other mentions are proposals, not evidence.** The only other committed files that
  - Fix: MCP `readOnlyHint` and `destructiveHint` could supply the read/write classes for such negative controls (untested here). They are self-declared hints, so the null is provable only where classification errs toward "write" and the outcome depends only on the final written state, as with hidden tests on a final patch (§4.2).

- **UPHELD** (OVERSTATED, minor): "TrajectoryStore's prefix dedup already finds twins."
  - Source: experiments/hindsight/PREREG.md lines 15-24; hindsight_audit/twins.py; research/notes/r2_judgment_product_hiring_investors.md line 25; report §5.3
  - Auditor: The study's twins share byte-identical commands and observations, but their free-text thoughts differ, so the study splices donor reasoning into both. TrajectoryStore content-hashes each item, assistant messages included, and keeps per-call hash lists. Item-level hashing would therefore not mark these runs as sharing a prefix without a commands-and-observations key and a join. The only repo support is an assertion in redteam_interpretation.md line 365 ('exposed for free by TrajectoryStore content hashing'). §5.3 also notes that strong agents' reasoning diverges at step 1, which leaves few exact-history matches.
  - Verifier: The only committed description of TrajectoryStore is research/notes/r2_judgment_product_hiring_investors.md line 25. It says TrajectoryStore content-hashes individual items (message, tool call, tool result), stores each item once, and keeps an ordered hash list per LLM call. That is item-level dedup. It is not a prefix-dedup tree, and it has no twin-finding feature. research/00_judgment_labs_thesis.md line 50 describes it only as "dedup of resent chat history".

The twins in the study are not item-identical. experiments/hindsight/PREREG.md lines 15-24 defines twins by byte-identical commands and observations, and says the free-text thoughts differ, so donor thoughts are spliced in. research/notes/redteam_methods.md line 64 finds the twins' own thoughts identical in only 5.8% of prefix steps. Twin-finding in the repo is done by separate code that keys on actions plus observations: experiments/twins/find_twins.py and hindsight_audit/twins.py. Hashing each whole assistant message would therefore not mark these runs as sharing a prefix.

I looked for a source that supports the claim as written. I found only unbacked assertions:
- research/notes/redteam_interpretation.md line 365 ("prefix twins are exposed for free by TrajectoryStore content hashing") and line 472.
- ideas/INDEX.md line 313 ("twins that content hashing already exposes").
- REPORT.md line 107 ("prefix-deduplicated trees").

None of these shows how the hashing would find twins. ideas/INDEX.md line 175 describes the 
  - Fix: TrajectoryStore's per-item content hashes make finding twins a cheap join, provided the key is commands and observations rather than whole assistant messages, because the sampled reasoning text differs between twins. Twins with opposite outcomes may be rare for strong agents or for unique user sessions.

- **UPHELD** (MISMATCH, minor): "report a *leakage coefficient*: the mean twin difference, with a CI and an A/A baseline from same-outcome twins."
  - Source: experiments/implicit/results/summary_haiku.md 'P3: A/A disagreement' section; report §3.3
  - Auditor: The same-outcome A/A placebo works as a comparison of disagreement rates (on-track 20.3% vs 11.5%). Its mean difference is about 0 by random orientation: 'Same-outcome pairs are oriented at random, so their mean difference is ≈ 0 by design and is not a test.' On quality the A/A check was uninformative (56.9% vs 54.5%).
  - Verifier: I could not find any committed source that uses same-outcome twins as a baseline for the mean twin difference. Every source treats the A/A placebo as a comparison of disagreement rates.

- **experiments/implicit/PREREG.md, P3 (lines 51-54):** the A/A statistic is "the share of pairs whose two labels differ ... OPP vs SAME", fitted with a logistic regression on |Δsteps|.
- **experiments/implicit/results/summary_haiku.md, "P3: A/A disagreement":**
  - Quality: 0.569 vs 0.545 (logit +0.070, SE 0.180), so not informative.
  - On-track: 0.203 vs 0.115 (logit +0.680, SE 0.260).
  - The same-arm mean(A − B) is printed only as a sanity check: "should be ~0 by random orientation".
- **The report's own §3.3 (lines 230-233):** "this check is informative for on-track only. Same-outcome pairs are oriented at random, so their mean difference is ≈ 0 by design and is not a test."
- **research/notes/novelty_hindsight_exchange_rates.md (lines 289 and 299):** proposes "a leakage coefficient, with CIs, for each question type" and, separately, same-outcome twins "as the A/A placebo". It never makes the placebo a baseline for the mean difference.
- **REPORT.md line 519:** has the same sentence as the snapshot, so it is not independent support.

The §7 wording attaches the A/A baseline to the mean-difference coefficient. By the report's own design that baseline is about 0 and is not a test, and the disagreement-rate version told us nothing on quality. The flag is correct and minor.
  - Fix: report a *leakage coefficient*: the mean S − F twin difference with a CI, plus an A/A check comparing the twin disagreement rate against same-outcome twins (informative for low-noise labels such as on-track; same-outcome mean differences are ≈ 0 by design).

- **UPHELD** (OVERSTATED, minor): "It trims the stated-verdict leak by about a
     quarter and makes no detectable change to the implicit one."
  - Source: experiments/debias/results/summary_exp8_haiku.md, X1 and X2 tables
  - Auditor: The quarter reduction holds only for explicit quality (ratio 0.72 [0.52, 0.97]; drop +0.158 [+0.017, +0.300]). For explicit on-track the ratio is 0.65 [0.31, 1.09], with no detectable reduction. All results come from one judge (Haiku).
  - Verifier: The only committed source is /home/user/judgement/experiments/debias/results/summary_exp8_haiku.md (plus tests_exp8_haiku.csv), and it covers one judge, Haiku. Its X1 table supports "about a quarter" only for explicit quality (q1): ratio 0.72 [0.52, 0.97], drop +0.158 [+0.017, +0.300]. For the other primary explicit label, on-track (q3), the ratio is 0.65 [0.31, 1.09] and the drop is +0.067 [-0.013, +0.150], so no reduction is detectable there. X2 backs the second half of the sentence: implicit q1 ratio 0.99 [0.51, 1.98] and q3 ratio 0.68 [0.17, 1.52], both with drop CIs that include zero.

The report's own body agrees with the narrower reading. Line 35 says "explicit quality leak by about a quarter", and §3.4 (line 289) says the quality drop "is the only process-label reduction whose CI excludes zero" and adds "(one judge, Haiku)". The §7 sentence drops both the quality qualifier and the one-judge caveat, so it reads as a general claim about the stated-verdict leak. No committed file supports that broader reading.

The flag is correct but minor: the "quarter" figure is accurate for the headline quality label and the implicit-leak half is accurate as written.
  - Fix: With Haiku, it trims the stated-verdict leak on quality by about a quarter (ratio 0.72 [0.52, 0.97]), and makes no detectable change on on-track or on the implicit leak.

- **UPHELD** (MISMATCH, minor): "Report the impact of an issue as a per-step hazard among runs still at risk"
  - Source: experiments/immortal/PREREG.md line 53; experiments/immortal/RESULTS.md lines 9-11, 146-152
  - Auditor: The validated estimator is stacked landmarks: the difference in eventual resolve rate between runs exposed by step t−1 and unexposed runs still running at t (t = 5, 10, ..., 40). It is not a per-step hazard model. It also attenuates real harms, recovering 35-52% of a planted −5 pp harm, and reaches a referee slope of only 0.45.
  - Verifier: The flag is correct. experiments/immortal/PREREG.md lines 51-56 define the validated estimator as LM, stacked landmarks. At each t in {5, 10, ..., 40}, the risk set is runs still running at step t, exposure means onset at or before step t−1, and the outcome is the eventual resolve rate y, fitted with task×t fixed effects. RESULTS.md line 158 says the same: "Exposure for LM is counted up to step t−1, among runs still running at step t." That is a contrast in eventual success, not a per-step hazard (the chance of the event at step t given survival to t). No hazard estimator was fitted or validated.

The section's own supporting number is a landmark result. The 2 of 200 figure in the same item (REPORT.md line 525) comes from LM. The report's §4.1 (REPORT.md line 321) also describes landmarks correctly as "exposed by step t−1, among runs still running at t."

The only committed text that uses the hazard wording is in the ideation files, which do not support the claim:
- ideas/gen_temporal.json, experiments/temporal_pilot/write_ideas.py: "We provide per-step-at-risk hazard rates instead."
- ideas/tournament_A.json line 584: "the fix (per-step at-risk hazards)."
These are pre-experiment proposals. gen_temporal.json itself lists discrete-time hazards as a separate estimator (d), apart from landmarks (b), and only landmarks were run. The word "hazard" in PREREG.md lines 154-155 and sim_check.py refers to the simulator's data-generating process, not the reported estimator.

The flag's
  - Fix: Report the impact of an issue as a landmark contrast (eventual success of runs exposed by step t−1 vs not, among runs still running at step t, for t = 5, 10, …, 40), not as "ever occurred vs success"; note that landmarks shrink real harms (they recover 35-52% of a planted −5 pp harm), so a landmark zero is weaker evidence of no harm.

- **UPHELD** (OVERSTATED, minor): "They are usable as a reward-validation check
     and as a direct policy-improvement signal, e.g. "stop writing repro scripts first" for the Llama agent."
  - Source: research/notes/redteam_interpretation.md §11 (lines 428-440); report §5.3 'Reading (hypothesis)'; §5.2
  - Auditor: Branch effects estimate the advantage under the current policy ('choose A, then continue with the current policy'). The red team notes that this advantage 'could flip as the policy improves'. No policy change was tested. The report itself labels the 'free improvement signal' reading a hypothesis. The repro harm is measured against search (−4.4 pp; −6.6 pp at the first action).
  - Verifier: I found no committed source that supports the sentence as written. Every source that makes the "improvement signal" reading labels it a hypothesis, and the example goes further than what was measured.

- **experiments/replication_openhands/RESULTS.md (lines 33-41)**: the statement that "a significant branch effect is a free, label-free estimate of advantage" and the "policy-improvement reading of the same estimator" both sit under the heading "Interpretation (stated as a hypothesis, not a pre-registered finding)".
- **The report's own §5.3** (REPORT.md lines 466-470): the "free improvement signal from logs" line appears under "Reading (hypothesis)". §7 states the same idea as a plain fact ("usable ... as a direct policy-improvement signal") and drops that label.
- **research/notes/redteam_interpretation.md §11 (lines 430-440)**: the estimand is "choose A, then continue with the current policy", and the advantage "could flip as the policy improves". No experiment changed the policy and measured the gain.
- **ideas/INDEX.md line 30**: mentions "held-out one-step policy improvement", but only as a proposed headline-if-works table in an ideas file, not as a reported result.
- **Exp 3**: the "gain from following the judge" (+12.2 pp) is an estimate computed from branch outcomes, not a change to the policy, so it does not test the claim either.
- **The example**: "stop writing repro scripts first" generalizes past the measured contrast. §5.2 measures the harm only against search, a
  - Fix: They are usable as a reward-validation check
     and, as an untested hypothesis, as a one-step improvement signal for the current policy, e.g. preferring search over a repro script at the first action for the Llama agent (−6.6 pp [−9.2, −4.2] vs search).

## 9. Reproducibility and audit trail, and 10. Novelty and related work

- **UPHELD** (MISMATCH, major): "**Deviations** are appended to each pre-registration and listed in each RESULTS file."
  - Source: experiments/hindsight/PREREG.md:91-103; experiments/decisions/PREREG.md:58-60; experiments/dashboard/PREREG.md:49-51; experiments/implicit/PREREG.md, PREREG_exp7.md, PREREG_exp6_opus.md, experiments/debias/PREREG.md (no Deviations section); experiments/CORRECTIONS.md; `ls experiments/*/RESULTS*.md`
  - Auditor: Only the Exp 1 PREREG has appended deviations, and those are protocol notes (instruction file, stray tool calls). decisions/PREREG.md and dashboard/PREREG.md still read 'Deviations: (none yet)', even though CORRECTIONS.md documents substantive Exp 3 analysis changes (LRO ground truth, task-cluster bootstrap, precision weights) and Exp 1 analysis changes (sign-flip p, Holm(6), batch FE). The Exp 6, Exp 7, Exp 6-Opus and Exp 8 PREREGs have no Deviations section. RESULTS.md files exist only for Exp 5 (replication_openhands), immortal and provable_nulls. Exp 1-4 and 6-8 have no RESULTS file.
  - Verifier: I upheld the flag after checking the committed files. Only experiments/hindsight/PREREG.md (lines 91-103) has appended deviations. Those entries are dated protocol notes on the instruction file and stray judge tool calls, and the "(none yet)" line was left above them. experiments/decisions/PREREG.md:58-60 and experiments/dashboard/PREREG.md:49-51 still read "Deviations: (none yet)". Yet experiments/CORRECTIONS.md lists 12 analysis changes to Exp 1 and also changes to Exp 3, made after the red team, and none of these were appended to either PREREG. experiments/implicit/PREREG.md:63-64 promises that "Any deviation will be appended below with a timestamp", but nothing follows. PREREG_exp7.md, PREREG_exp6_opus.md and debias/PREREG.md have no Deviations section. Only three experiments have a committed RESULTS file: replication_openhands/RESULTS.md:55, immortal/RESULTS.md:283 and provable_nulls/RESULTS.md:215, each with a Deviations section. Exp 1-4 and 6-8 have only results/summary_*.md files. The Exp 1 summaries mention the PREREG deviations only as a batch-exclusion sensitivity check. The only other committed sources that make this claim are README.md:50 ("Deviations are appended to it and listed in the results") and REPORT.md:564. Both are restatements of the claim, not evidence for it. One more point: the README says "Every experiment folder has a PREREG.md", but implicit/ also uses PREREG_exp7.md and PREREG_exp6_opus.md. So no committed source supports the claim as written.
  - Fix: **Deviations:** protocol deviations for Exp 1 are appended to its pre-registration (experiments/hindsight/PREREG.md). The analysis changes made to Exp 1 and Exp 3 after the red team are listed in experiments/CORRECTIONS.md, not in those pre-registrations. Exp 5, the immortal-steps study and the provable-nulls study list their deviations in their RESULTS.md files. The other pre-registrations (Exp 3, 4, 6, 6 with Opus, 7 and 8) record no deviations.

- **UPHELD** (OVERSTATED, major): "experiments/audit/judge_tool_audit.py parses every judge transcript."
  - Source: experiments/audit/judge_tool_audit.py:5-6 (ALLOWED_READ/WRITE regexes cover only /home/user/data/(hindsight|decisions|dashboard)); judge_tool_audit.txt notes dated ~03:20 UTC; git log: audit committed 3a1c3da at 03:02 and never updated; experiments/hindsight/PREREG.md deviations (b)
  - Auditor: The audit was run and committed at 03:02, before any Exp 6, Exp 7, Exp 8 or Exp 6-Opus judging (Exp 6 labels 03:16, Exp 7 03:21, Exp 8 at 21:xx). Its allow-list has no implicit/ or debias/ paths, and its 13 flagged calls include none from those experiments, so it covers Exp 1-4 judges only. The Exp 1 PREREG also records stray calls the audit output does not list: b009 listed its own output directory, and b005 made a list_events call on the parent session that 'could in principle have shown other judges' activity'. So even the Exp 1 coverage looks incomplete.
  - Verifier: I found no committed source that supports "every judge transcript". README.md:42 says the same thing ("Judge-integrity audit over every judge transcript"), but it is only another assertion, not evidence. The committed sources point the other way:
(1) git log shows experiments/audit/judge_tool_audit.py and judge_tool_audit.txt were committed once, in 3a1c3da at 2026-12-09 03:02. Commit 325a581 touched experiments/audit/ later, but only to add the claims-audit record (CLAIMS_AUDIT_wave1.md), not to re-run this audit. Exp 6 results came at 03:16 (c57a7f9), Exp 7 at 03:21 (cfe6c8d), and Exp 6-Opus and Exp 8 were pre-registered at 03:23-03:25 and judged around 21:xx. So no Exp 6-8 transcript existed when the committed audit ran.
(2) The script's ALLOWED_READ and ALLOWED_WRITE patterns (lines 5-6) cover only /home/user/data/(hindsight|decisions|dashboard). Exp 6-8 judges read from /home/user/data/implicit and /home/user/data/debias (see experiments/judge_instructions/implicit.md and debias.md). If those judges had been parsed, their reads would have been flagged, and the committed output lists 13 flagged calls, none from those experiments. The output also includes dashboard batch g08, which fits a run that covered Exp 1-4 only.
(3) experiments/hindsight/PREREG.md deviations (b), lines 97-101, record stray calls the audit output never lists: b009 listed its own output directory, b012 queued and deleted a reminder, and b005 made a list_events call on the parent session that "could in
  - Fix: experiments/audit/judge_tool_audit.py parses the judge transcripts of Exp 1-4. It was run and committed at 03:02 UTC, before the Exp 6, 7, 8 and Exp 6-Opus judges ran, so those judges were not audited. Among the transcripts it parsed, it found no read of an answer key or of another judge's output. Stray calls are listed in its output and in the Exp 1 PREREG deviations (b). b005's list_events call on the parent session could in principle have shown other judges' activity, but it came after b005 had written its labels.

- **UPHELD** (OVERSTATED, major): "(d) quantifying the dashboard leakage share at step level with an as-of control;"
  - Source: research/notes/novelty_hindsight_exchange_rates.md:20-22, 101-110, 157-170 (C2, C4 verdicts); git log: novelty audit committed 5668498 at 02:57, before the Exp 4 results (8e2754b, 03:09)
  - Auditor: The novelty audit rates C2 (dashboard phantom root causes) 'PARTIALLY NOVEL (borderline NOT NOVEL)' and says it 'largely reduces to 2611.29354', which already shows verdict disclosure inflating discrimination by +0.103 AUC on identical agent trajectories. It rates C4 (as-of judging as the fix) 'NOT NOVEL'. The only part of C2 it calls new is the twin demonstration (true within-pair effect exactly zero), not the Exp 4 design. No committed audit assesses Exp 4's leakage-share measurement.
  - Verifier: The flag holds. I found no committed source that supports calling (d) "New".

1) Section 10 says its list comes "From the novelty audit", which is research/notes/novelty_hindsight_exchange_rates.md. That audit was committed only in 5668498 (02:57), and `git log` shows no later change to it. The Exp 4 results arrived afterwards in 8e2754b (03:09), the commit that first reports leakage shares of 0.32 and 0.45. The design and builder are a few minutes older (43d1f12, 02:50), but the audit never discusses Exp 4, its leakage-share estimand, or a dashboard as-of control.

2) What the audit says about the relevant claims:
- C2 (dashboard phantom root causes) is "PARTIALLY NOVEL (borderline NOT NOVEL)" (line 20). The audit says it "largely reduces to 2611.29354" (line 109), which shows verdict disclosure inflating discrimination by +0.103 AUC on identical agent trajectories (lines 27-29, 90). The only part it calls new is the twin demonstration where the true within-pair effect is zero (lines 20, 105).
- C4 (as-of judging as the fix) is "NOT NOVEL" (lines 22, 166-173). It cites ReplayRCA 2610.41025, which already compares post-hoc diagnosis with prefix-only oversight against causal ground truth. The audit's leftover "twin-validated" measurement is not what Exp 4 does: Exp 4 uses 150 single runs in 3 conditions, not twins.
- Its "How to sharpen" item 4 (lines 291-295) proposes a different dashboard result (drivers that survive adjustment on twins), not a leakage share.

3) Other place
  - Fix: (d) a step-level measurement of the dashboard leakage share against an as-of control on a realistic sample (Exp 4). This was not novelty-audited: the audit predates Exp 4. It rates the mechanism as published (2611.29354: verdict disclosure, +0.103 AUC) and rates as-of judging as a remedy NOT NOVEL (C4), so this is at most a step-level replication expressed as a leakage share;

- **UPHELD** (UNSOURCED, minor): "(c) the reproduce-first reversal, and the policy-calibration reading across a weak and a strong agent;"
  - Source: research/notes/novelty_hindsight_exchange_rates.md:206-207 (C5 novel parts); report §5.3 'Reading (hypothesis)'; experiments/replication_openhands/RESULTS.md
  - Auditor: The novelty audit names the Llama reproduce-first reversal as new (C5 ii). It does not assess a 'policy-calibration reading'. It was written before Exp 5 and never updated. In the report body (§5.3) the policy-calibration idea is explicitly labelled 'Reading (hypothesis)'. Exp 5 found R1 underpowered (the strong agent never branches create_repro|search) and no transferable held-out signal (slope 0.07 ± 0.30).
  - Verifier: Section 10 presents its list as findings "From the novelty audit (78 arXiv queries, every cited id verified)". Part (c) is only half covered by that audit.

- **Reversal: covered.** research/notes/novelty_hindsight_exchange_rates.md, C5 verdict (about lines 206-207), lists as novel "(ii) The empirical reproduce-first reversal for a Llama-3.1 SWE-agent". Line 195 adds "Reproduce-first harm: no prior found".
- **Policy-calibration reading: not covered.** Neither novelty note (novelty_hindsight_exchange_rates.md, novelty_check_natural_experiments.md) assesses it. A grep for calibrat, Qwen, OpenHands, "strong agent" and entropy across both notes finds nothing relevant; the only "calibration" hits are about offline-to-online exchange rates and OHDSI p-value calibration.
- **Timing.** The novelty note was last committed in 5668498, before Exp 5 (abfc7e7). The weak-vs-strong comparison comes from Exp 5, so the audit could not have covered it.
- **Labelled as a hypothesis where it appears.**
  - experiments/replication_openhands/RESULTS.md heads it "Interpretation (stated as a hypothesis, not a pre-registered finding)".
  - REPORT.md §5.3 labels it "Reading (hypothesis)".
- **The repo's own text undercuts the novelty claim.** RESULTS.md calls it "the policy-improvement reading of the same estimator that RL papers use on-policy (TEMPO/GiGPO)". The novelty audit already marks that estimator, and step value as advantage (PAV 2410.08146), as not novel.
- **The reversal was found for one 
  - Fix: (c) the reproduce-first reversal for the Llama-3.1 SWE-agent (novelty-audited). The policy-calibration reading across a weak and a strong agent (§5.3) is a hypothesis offered here and was not covered by the novelty audit;

- **UPHELD** (MISMATCH, minor): "A claims audit checked every section against the committed results."
  - Source: experiments/audit/CLAIMS_AUDIT_wave1.md:7-19
  - Auditor: Wave 1 covered 10 audited sections: 2, 3/3.1, 3.3, 3.4, 4/4.1, 4.2, 5/5.1/5.2, 5.3, 6 and 8. It did not cover the TL;DR, §1, §3.2 (Exp 4), §5.4 (Exp 3), §7, §9, §10 or §11. No later audit wave is committed.
  - Verifier: The flag is correct. I could not find any committed source that supports "every section".

- **The wave 1 table covers 10 sections.** experiments/audit/CLAIMS_AUDIT_wave1.md:7-19 lists §2, §3/3.1, §3.3, §3.4, §4/4.1, §4.2, §5/5.1/5.2, §5.3, §6 and §8, for 332 claims in total.
- **The audited snapshot had sections the audit skipped.** The audit used the report at commit d31920f. That snapshot already had the TL;DR, §1, §3.2 (Exp 4), §5.4 (Exp 3), §7, §9, §10 and §11, and none of these is in the audit table. So the claim is overstated even for the report version that was audited, not only for the current one.
- **No later audit wave is committed.** `git ls-files` shows only CLAIMS_AUDIT_wave1.md, claims_audit_to_md.py, judge_tool_audit.py/.txt and some unrelated regex audit files under experiments/audit and elsewhere. A grep for "wave 2" or "claims audit" outside REPORT.md finds only the wave 1 file. The latest commit (325a581) records wave 1 only.

The report's own next bullet ("Wave 1: 332 claims in 10 sections") also contradicts "every section".
  - Fix: A claims audit checked the results sections against the committed results (wave 1: sections 2-6 and 8, except 3.2 and 5.4).

- **UPHELD** (OVERSTATED, minor): "ideas/tournament_A.json (54 ideas ranked)"
  - Source: ideas/tournament_A.json: 'notes'[0], 'scores' (24 entries), 'top12' (12 entries), clusters (54 members)
  - Auditor: The 54 ideas were grouped into 24 clusters. 'Each of the 24 clusters is scored once, on its best representative', and a top 12 is ranked. Individual ideas were not each ranked.
  - Verifier: I checked ideas/tournament_A.json directly. It contains 24 clusters whose members add up to 54 ideas. It has 24 'scores' entries, one per cluster representative, sorted by total from 39 down to 29, plus a 'top12' list of 12 ranks. notes[0] says: "Each of the 24 clusters is scored once, on its best representative." The other 30 ideas have no score or rank of their own. They are only listed as cluster members. ideas/INDEX.md and ideas/TOURNAMENT_BRIEF.md hold no ranking of all 54 ideas either. The only committed text that matches the report's wording is README.md line 47, "Ideation tournament (54 ideas, ranked)", and the report's own earlier copy in REPORT.md line 568. Both are summaries written by the authors, not the underlying data, and the JSON contradicts them. So "54 ideas ranked" is overstated. All 54 ideas went into the tournament, but only the 24 cluster representatives were scored and ranked. One small correction to the auditor's suggested fix: all 24 representatives are ordered by score, not only the top 12, so my wording below says that.
  - Fix: ideas/tournament_A.json (54 ideas grouped into 24 clusters; each cluster scored and ranked on its best representative, with a top 12)

- **UPHELD** (OVERSTATED, minor): "**Product novelty:** none of this appears in Judgment's public docs, blog or judgeval repo."
  - Source: research/notes/novelty_hindsight_exchange_rates.md:39-48
  - Auditor: The audit grepped Judgment's docs, blog and judgeval repo for hindsight, outcome-blind/aware, as-of, prefix-only and blinding, and concludes that 'C1-C4 are new relative to Judgment's public material'. It notes one adjacent docs instruction ('Ignore wording and formatting preferences...') as an informal invariance rule relevant to C6. It does not state a product-novelty check for the natural-experiment yardstick or negative controls.
  - Verifier: I upheld the flag as a minor overstatement. The report says no item (a) to (e) appears in Judgment's public material. The only committed product check, in research/notes/novelty_hindsight_exchange_rates.md lines 38-46, does not support a claim that broad.

1. **What was searched.** The audit grepped judgeval, docs.judgmentlabs.ai/llms-full.txt and the 9 blog posts for "hindsight", "outcome-blind/aware", "as-of", "prefix-only" and blinding.
2. **What it concludes.** Its explicit conclusion is limited: "So C1-C4 are new relative to Judgment's public material. That is product novelty, not research novelty."
3. **What it found nearby.** Line 44 names one adjacent idea in the docs: "Ignore wording and formatting preferences that don't change the booking". It calls this "an informal invariance rule, relevant to C6, not a test". C6 is item (e), the execution-semantics negative controls. So the source qualifies (e) and does not state it is absent.

I looked for other committed support and found only partial coverage:
- **Item (b).** Line 328 of the same note lists an "exchange rate" column next to judge agreement as a deployable addition. research/notes/r2_judgment_product_hiring_investors.md line 178 says alignment is only a raw agree/disagree badge, with no statistics in the core workflows. Together these reasonably support (b) being new to the product.
- **Item (c).** Line 195 says there is no prior for the reproduce-first harm, but that is the arXiv search, not a check of Judgmen
  - Fix: **Product novelty:** Judgment's public docs, blog and judgeval repo never mention hindsight, outcome blinding or as-of judging (checked 2026-12-09), and judge alignment there is only an agreement badge. So (a), (b) and (d) are new relative to its product. The docs contain only an informal invariance rule adjacent to (e).

## 11. Limitations

- **Rejected** (MISMATCH, major): "**Statistics:** Exp 7 and 8 use one judge (Haiku)"
  - Source: experiments/implicit/results/summary_exp6_opus.md line 3; experiments/implicit/PREREG.md lines 30-31
  - Auditor: Exp 6 (the 350 opposite-outcome pairs behind the 470-pair implicit-leak headline) was judged by Haiku only. The pre-registered Opus repeat has 'Opus Exp 6 OPP items labeled: 40/700 (complete pairs 0/350)', so its Exp 6-only and O2 (Haiku vs Opus) cells are all NaN. The only Opus implicit evidence is the 120 Exp 1 'none' pairs.
  - Verifier: The sentence as written is true, and committed files back it. experiments/implicit/results/summary_exp7_haiku.md line 1 reads "Exp 7: what carries the implicit leak? judge = haiku" and has no Opus run. experiments/debias/results/summary_exp8_haiku.md line 1 reads "judge = haiku", and experiments/debias/PREREG.md line 20 reads "Arms (judge: Claude Haiku ...)". So "Exp 7 and 8 use one judge (Haiku)" is accurate.

The auditor's facts about Exp 6 are also correct. summary_exp6_opus.md line 3 shows "Opus Exp 6 OPP items labeled: 40/700 (complete pairs 0/350)", and every Exp 6-only and O2 cell is NaN, so Exp 6 is Haiku-only too. But that makes this limitations bullet incomplete, not wrong, unsupported or overstated. The report says nothing false about Exp 6's judges, and it discloses the gap elsewhere:
- The headline (line 30) labels the 470-pair implicit result "(Haiku; Holm p = 1e-4)".
- The §3.3 table header (line 225) reads "Haiku, no outcome statement".
- §3.1 (line 179) says the pre-registered Opus repeat on Exp 6's 350 pairs is "in progress".
- §3.1 states Opus's implicit result as n = 120 (Exp 1 only).

The bullet could still be improved by adding Exp 6, for example: "Exp 6, 7 and 8 use one judge (Haiku); the Opus repeat of Exp 6 has 0 of 350 complete pairs." That is a completeness fix, not a correction of a false claim.

- **Rejected** (MISMATCH, major): "one agent family for the twin and judge experiments
  (Llama-3.1 SWE-agent)"
  - Source: experiments/immortal/RESULTS.md lines 346-347; experiments/replication_openhands/RESULTS.md line 64; experiments/provable_nulls/PREREG.md lines 45-53
  - Auditor: The single-agent limit is not confined to the twin and judge experiments. Immortal steps (§4.1) lists 'One agent, one dataset': Llama-3.1-70B SWE-agent, one system prompt, nebius trajectories, with no frontier replication. The reproduce-first reversal and the calibration slopes are Llama SWE-agent only. Exp 5 lists 'One strong agent, one scaffold, Python repos only.' Only the provable-nulls frontier arm uses the multi-agent leaderboard.
  - Verifier: I'm not upholding this flag. The quoted text only talks about the twin and judge experiments, and for those it is correct: every one of them uses the Llama-3.1 SWE-agent runs from nebius.
- Exp 1 (twins/hindsight): experiments/hindsight/PREREG.md line 15 says "80,036 runs of Llama-3.1 8B/70B/405B SWE-agent".
- Exp 4 (dashboard): experiments/dashboard/PREREG.md line 15 says "150 Nebius SWE-agent runs by Llama-3.1-70B".
- Exp 6 and 7 (implicit): experiments/implicit/PREREG.md line 19 says "Llama-3.1 SWE-agent twins from nebius/SWE-agent-trajectories".
- Exp 3 (decisions): experiments/decisions/find_decision_nodes.py line 21 reads /home/user/data/derived/nebius_cmdseq.parquet, which is the same nebius SWE-agent data.
- Exp 8 reuses the Exp 1 and Exp 6 items, and Exp 2 uses the same twin pairs.
- The report's own §2 (line 119) also names the twin data as "nebius/SWE-agent-trajectories (Llama-3.1 SWE-agent, 80k runs)".

So nothing in the quote is wrong, unsupported or overstated. The auditor's real point is that the limitations bullet leaves out other single-agent analyses: immortal steps, the calibration slopes and the reproduce-first reversal (Llama only), and Exp 5 (one agent on one scaffold). That is a fair point about completeness, but it says the limitation is understated, not that the claim is false. The report body already says those analyses are single-agent: §4.1 "74,277 Llama-70B runs", the §5.2 title "(Llama-3.1-70B SWE-agent)", and TL;DR line 40 "on Llama-3.1 SWE-agen

- **UPHELD** (MISMATCH, minor): "**Datasets:** two public SWE datasets (Python repos)"
  - Source: REPORT snapshot §9 lines 577-578; experiments/replication_openhands/PREREG.md line 19; experiments/provable_nulls/PREREG.md line 52
  - Auditor: Three public datasets were used: nebius/SWE-agent-trajectories, nebius/SWE-rebench-openhands-trajectories (Exp 5) and nebius/SWE-rebench-leaderboard-trajectories (provable-nulls frontier arm, Python split).
  - Verifier: I found no committed source that supports "two public SWE datasets". The only match for that phrase, or any variant of it, is the Limitations line itself (REPORT.md:600). The report's own §9 Data entry (snapshot lines 577-578) lists three public datasets: nebius/SWE-agent-trajectories, nebius/SWE-rebench-openhands-trajectories and nebius/SWE-rebench-leaderboard-trajectories. The report also says it used the third one: §4.2, around line 376, reads "Data: the SWE-rebench leaderboard, 32 agent configs, 16,408 runs on 110 tasks". The pre-registrations confirm this. experiments/replication_openhands/PREREG.md uses the SWE-rebench OpenHands dataset. experiments/provable_nulls/PREREG.md (around lines 50-52) describes a frontier arm built from raw /home/user/data/swe_rebench_lb/python_spring2026 parquet files (18,468 runs, 110 tasks). I considered whether the two SWE-rebench datasets could count as one "SWE-rebench" source, but §9 lists them as separate datasets. So "two" undercounts. The "Python repos" qualifier holds, because the leaderboard arm uses the Python split.
  - Fix: **Datasets:** three public SWE datasets (Python repos): Nebius SWE-agent, SWE-rebench OpenHands and the SWE-rebench leaderboard

- **Rejected** (MISMATCH, minor): "Exp 3's per-node truths are noisy (55% of nodes have no
  successes)"
  - Source: experiments/hindsight/results/summary_exp2.md lines 1-5; experiments/hindsight/PREREG.md line 77-79
  - Auditor: This flags an omission next to the quoted line, not a fault in it. Exp 2, the rubric-mining null (0 of 180), used one judge (Opus) on 60 pairs, but the Statistics bullet does not list it among the single-judge or small-sample results. The 55% figure itself checks out: summary_haiku.md and summary_opus.md line 51 give 55% under all-runs rates and 56% under the leave-representative-out truth.
  - Verifier: The quoted claim is correct and supported by committed sources. Line 51 of both /home/user/judgement/experiments/decisions/results/summary_haiku.md and summary_opus.md defines uninformative nodes as "no success in either branch" and reports "55% with all-runs rates and 56% under LRO". /home/user/judgement/experiments/CORRECTIONS.md line 151 gives the same figures, and research/notes/redteam_methods.md line 299 says "55% of nodes have zero successes in both branches". The auditor agrees the 55% figure checks out. Its complaint is an omission next to the quote: Exp 2 is not listed as a single-judge result. That does not make the quoted text wrong. The report also states this limitation in §6 ("with one Opus miner on 60 same-task twin pairs"), backed by experiments/hindsight/results/summary_exp2.md lines 1-3 ("judge = opus", "Items: 60/60, differences: 180"). Adding Exp 2 to the Statistics bullet would be an optional improvement, not a fix to a wrong claim. The "55-56%" change is also optional, because 55% is the all-runs figure the sources give first.

## Notes on how the upheld fixes were applied (coordinator)

- **§9 deviations.** Instead of only rewording the claim, the missing "Deviations" sections were appended to the
  pre-registrations of Exp 3, 4, 6, 7 and 8; Exp 6 with Opus gets its section when that run finishes. The stale
  "(none yet)" line in the Exp 1 pre-registration was removed. REPORT §9 now says where each experiment records them.
- **§9 judge integrity.** Instead of narrowing the claim, experiments/audit/judge_tool_audit.py was extended to the
  Exp 6, 7 and 8 judges (and to Opus), with a check for item reads off the judge's own batch list, and rerun
  (experiments/audit/judge_tool_audit.txt). No judge touched an answer key or another judge's output.
- **§10 product novelty.** The verifier's text said "(a), (b) and (d) are new relative to its product". The source
  (research/notes/novelty_hindsight_exchange_rates.md) checks only the hindsight / outcome-blinding claims (C1-C4) against
  Judgment's material, so the applied text says (a), (d) and as-of judging, and that (b), (c) and (e) were not checked.
- **§1 fixed effects.** Applied as "remove none of these (they shrink the last two)", since fixed effects leave the
  within-pair leak unchanged and shrink the exposure-length and provable-null effects.
- Other fixes were applied as suggested, with minor rewording.
