# Claims audit, wave 1 (report snapshot at commit d31920f)

One auditor per section checked every claim against committed files and returned the claims it could not verify
(MISMATCH, UNSOURCED or OVERSTATED). An independent verifier then tried to refute each flag. Upheld flags were
fixed in REPORT.md; rejected flags were left as written.

| Section | Claims checked | Flagged | Upheld |
|---|---|---|---|
| 2. Two free instruments | 16 | 3 | 2 |
| 3. Outcome leakage (intro) and 3.1 Exp 1 | 46 | 3 | 3 |
| 3.3 Exp 6 and Exp 7 | 40 | 5 | 5 |
| 3.4 Exp 8 | 34 | 4 | 4 |
| 4. Judge-free phantom drivers (intro, channel table) and 4.1 Immortal steps | 34 | 1 | 1 |
| 4.2 Provable nulls | 42 | 8 | 5 |
| 5. Natural experiments (intro), 5.1 Calibration and 5.2 The reproduce-first reversal | 66 | 6 | 5 |
| 5.3 Exp 5: a second, stronger agent | 28 | 6 | 4 |
| 6. Rubric mining did not confabulate (Exp 2) | 13 | 2 | 2 |
| 8. Toolkit | 13 | 3 | 3 |
| **Total** | **332** | **41** | **34** |

## 2. Two free instruments

- **UPHELD** (OVERSTATED, minor): "which the red team verified for all 8 renderings of every pair"
  - Source: research/notes/redteam_methods.md:26-28
  - Auditor: "Across all 120 pairs, the Phase-1 text (steps 1..k) is byte-identical in all 8 items (6 full + 2 as-of)." The check covers the 120 Exp 1 (hindsight) pairs only. It does not cover the 3,133-pair pool named in the next bullet, or the 350-pair Exp 6/7 item sets, which use a different rendering design.
  - Verifier: The cited source, research/notes/redteam_methods.md:26-28, says: "Across all 120 pairs, the Phase-1 text (steps 1..k) is byte-identical in all 8 items (6 full + 2 as-of)." That is the red team's whole identity check, and it covers only the 120 Exp 1 hindsight pairs (key.parquet / build_items.py in experiments/hindsight). I found no other committed source that supports the wider claim. I grepped research/, experiments/ and README.md for "byte-identical", "8 items", "all 8" and "donor":
- redteam_interpretation.md describes the spliced Phase 1 as byte-identical but reports no check over every pair.
- experiments/implicit/build_exp7.py prints its own check that the Exp 6 items re-render byte-identically. That is a script output, not the red team, and Exp 6/7 do not use the 8-rendering design. The PREREGs for those experiments state byte-identity as part of the design, not as something verified.
- Nothing checks the 3,133-pair Nebius pool, which the report names in the next bullet. Because the report never mentions the 120, "every pair" reads as covering that pool.
So the claim is overstated as the flag describes.
  - Fix: which the red team verified for all 8 renderings (6 full + 2 as-of) of each of the 120 Exp 1 pairs

- **UPHELD** (OVERSTATED, minor): "the action is as good as randomized"
  - Source: experiments/pilot/PILOT_FINDINGS.md:21-23; research/notes/novelty_check_natural_experiments.md:120; research/notes/novelty_hindsight_exchange_rates.md:315
  - Auditor: Nodes are defined by an identical action+observation history (experiments/decisions/find_decision_nodes.py; hindsight_audit/demo_nebius.py), not by identical reasoning text. The pilot describes the choice as 'as-if randomized given the observable history'. The novelty audit says clean identification needs a 'byte-identical history including reasoning', which these logs do not give at depth > 0. Section 2 itself notes that real twins' reasoning differs.
  - Verifier: I checked the cited sources and grepped the repo for "as good as random", "as-if random" and similar wording.

How nodes are defined: experiments/decisions/find_decision_nodes.py (lines 1-2 and 25-36) builds nodes from (cmd, obs) tuples only, i.e. an "identical action+observation history". Reasoning text is not part of the key.

Every careful source qualifies the claim:
- experiments/pilot/PILOT_FINDINGS.md:23 says the choice is "as-if randomized given the observable history". Lines 31-32 of the same file add the caveat that "the latent reasoning text differs across branches".
- research/notes/novelty_check_natural_experiments.md:24 and :120 say "as-if randomized given the full action+observation history".
- research/notes/novelty_hindsight_exchange_rates.md:315 lists "byte-identical history including reasoning" as an identification condition. These logs do not meet that condition at depth > 0.
- ideas/gen_economics.json:38 says "as-if randomized given identical observable prefixes, latent reasoning differs". ideas/gen_rl.json:38 notes that deeper decisions weaken as-if randomization.

The strongest support for the report is experiments/decisions/PREREG.md:14-18. It says runs "share a byte-identical history of commands and observations" and "the only difference between branches is the sampled choice". Even this source defines the history as commands plus observations, not reasoning. Its "only difference" claim conflicts with the pilot's own caveat, so it does not make the unq
  - Fix: the action is as-if randomized given the observable (command + observation) history. Earlier reasoning text can differ at depth > 0, so identification is exact only at depth 0

- **Rejected** (MISMATCH, minor): "and cluster standard errors by task"
  - Source: hindsight_audit/demo_nebius.py:30,40; hindsight_audit/DEMO_OUTPUT.txt:4; experiments/immortal/RESULTS.md:219
  - Auditor: The packaged instrument clusters by context. Its group key is instance_id|issue_h|sys_h|model_name, and DEMO_OUTPUT prints 'cluster SE by context'. Only the pilot (experiments/pilot/PILOT_FINDINGS.md:25, branchpoint_effects.py) and the OpenHands replication cluster by task.
  - Verifier: The flag rests on a difference that isn't real. It says the packaged instrument clusters by context, and that only the pilot clusters by task. But in this repo's own code, the pilot's "task" is that same context key.
- experiments/pilot/branchpoint_effects.py:8 sets df["ctx"] = instance_id|issue_h|sys_h|model_name.
- Line 39 stores task=ctx on each row.
- Line 54 clusters the SE with .groupby(R.task).
- The docstring at line 2 says "Node fixed-effects LPM, cluster SE by task", and experiments/pilot/PILOT_FINDINGS.md:25 says "cluster SE by task".
- experiments/pilot/heldout_branch_validation.py:8,41 also uses task=ctx.

So "cluster by task" is the repo's committed name for the unit instance_id|issue_h|sys_h|model_name. hindsight_audit/demo_nebius.py:30 uses exactly that key for `group`, and natural_experiments.node_effects clusters by that `group`. The demo's "cluster SE by context" and the pilot's "cluster SE by task" are the same clustering, numerically.

The red team also applies "task" to the joint fit the report describes. research/notes/redteam_methods.md:358 says "Joint node-FE, reference = search, task-cluster SE, all 210k rows", and §P.1 calls its task×model groups "task-cluster SE".

The report's wording follows a committed convention and matches what the code does. At most one could quibble that "task" here means task×model context rather than bare instance_id. That applies equally to the pilot, so it is not the mismatch the flag describes.

## 3. Outcome leakage (intro) and 3.1 Exp 1

- **UPHELD** (MISMATCH, major): "Exp 6 repeats this test with Opus on 350 more pairs (§3.3)."
  - Source: experiments/implicit/results/summary_exp6_opus.md line 3 (and the O1/O2 tables); also the report's own §3.3 tables, which are Haiku only
  - Auditor: "Opus Exp 6 OPP items labeled: 40/700 (complete pairs 0/350). Opus Exp 1 'none' complete pairs: 120/120. Pooled: 120." The 'Exp 6 only' column and every O2 judge-comparison cell are +nan. The pooled O1 result (+0.250 / +0.108) is just the Exp 1 n = 120 data again. No committed source has Opus results on the 350 Exp 6 pairs. §3.3 reports Exp 6 and Exp 7 for Haiku only.
  - Verifier: The flag holds; I found no committed source that supports the claim. experiments/implicit/results/summary_exp6_opus.md line 3 says "Opus Exp 6 OPP items labeled: 40/700 (complete pairs 0/350). Opus Exp 1 'none' complete pairs: 120/120. Pooled: 120." In that file, every "Exp 6 only" cell and every O2 cell is +nan. The pooled O1 values (+0.250 / +0.108) are the same as the Exp 1-only column, n = 120. In tests_exp6_opus.csv the exp6 column is empty and n = 120. experiments/implicit/results/opus_batches_exp6.csv has 700 rows, but its only columns are batch, pos and item_id: a batch assignment, not labels. git ls-files lists no Opus Exp 6 label file. The committed Opus label files are exp1_hindsight_opus, exp3_decisions_opus and exp4_dashboard_opus under experiments/labels/. analyze_exp6_opus.py is the script that writes the 40/700 line. In the report, §3.3 shows only Haiku tables ("Haiku, no outcome statement...", "Haiku, same 350 pairs"). The only other mentions, REPORT.md line 491 and README.md line 38, cite the pre-registration (PREREG_exp6_opus.md) and a directory description, not results. So the Opus repeat on 350 pairs was pre-registered but not completed, and §3.3 holds no Opus results.
  - Fix: A pre-registered Opus repeat on the 350 Exp 6 pairs (experiments/implicit/PREREG_exp6_opus.md) was not completed: only 40 of 700 items were labeled, with 0 complete pairs. The Opus implicit result therefore rests on these 120 Exp 1 pairs alone. §3.3 replicates the implicit channel for Haiku only.

- **UPHELD** (OVERSTATED, minor): "The red team showed that the labels move as rational updating would"
  - Source: research/notes/redteam_interpretation.md, issue 1 (lines 47-87)
  - Auditor: Issue 1 says "The data cannot tell outcome bias from rational updating, and parts of the data fit the Bayesian account." On the surprise-update evidence it says "this fits Bayes; it does not prove it." On explaining away it says "Treat it as inconclusive."
  - Verifier: The cited source, research/notes/redteam_interpretation.md, issue 1 (lines 47-87), is titled "The data cannot tell outcome bias from rational updating, and parts of the data fit the Bayesian account". It gives three pieces of evidence:
- Coherence: the implied p of 0.47 and 0.41 matches the judges' 46.5% forecast and the 42% resolve rate.
- Larger updates after surprising outcomes: "this fits Bayes; it does not prove it", because a ceiling or floor effect produces the same pattern.
- Explaining away: this fits Q3 but not Q1, and the source says "Treat it as inconclusive."

The strongest committed support for the report is line 514 of the same file, under "Claims that should NOT be made": "LLM judges are biased or irrational. The data are consistent with Bayesian updating (issue 1)." That supports "consistent with". It does not support "showed that the labels move as rational updating would". That wording says the red team established the match, when the red team says the data cannot tell the two accounts apart and that one test (Q1 explaining away) does not fit. The summary table (line 27) uses the same "cannot tell ... parts of the data fit" wording. No other committed file says this; git grep finds only the report itself (REPORT.md:126). The flag is correct as a minor overstatement.
  - Fix: The red team showed that the data cannot tell this from rational Bayesian updating, and that parts of the data (coherence with the judges' own forecasts, larger updates after surprising outcomes) fit the Bayesian account

- **UPHELD** (OVERSTATED, minor): "**The stronger judge resists the stated verdict, not the trajectory.**"
  - Source: experiments/hindsight/PREREG.md H6; experiments/hindsight/results/summary_opus.md Corrected analysis (batch FE table, splice-coherence table); experiments/implicit/results/summary_exp6_opus.md
  - Auditor: PREREG H6: "The magnitude comparison is exploratory." No committed test compares Opus with Haiku, or Opus implicit with Opus explicit; the pre-registered O2 comparison is all nan. Opus's implicit effects come from one study of n = 120. With batch FE their randomization p is 0.045 (quality) and 0.12 (on-track). The on-track effect depends on the donor twin (difference p = 0.026). The confirmatory Opus replication (Exp 6-Opus) was not completed. Also, on the production gap Opus moves 0.425 / 0.700 = 61% as much as Haiku on quality (60% on on-track); "less than half" holds only for the explicit swap.
  - Verifier: The flag is upheld. It is minor: the numbers behind the pattern are right, but the bold bullet states an exploratory, untested, single-judge comparison as a general finding.

What supports the report:
- experiments/hindsight/results/summary_opus.md, Corrected analysis. Opus explicit swap (H2) is q1 +0.233 [+0.163, +0.308] and q3 +0.062. Haiku's is +0.571 and +0.192, and the q1 CIs do not overlap. Opus implicit (H1) is q1 +0.250 [+0.125, +0.383], Holm(6) p = 0.0022, and q3 +0.108, Holm p = 0.0029.
- So the description "smaller explicit effect, implicit effect as large as explicit" matches the data. README.md line 16 and research/notes/redteam_interpretation.md (~line 240, "The explicit effect roughly halves with the stronger judge. The implicit channel may not shrink") say the same thing. Both are the project's own prose, not tests.

Why it is overstated:
1. experiments/hindsight/PREREG.md lines 67-68, H6: "The magnitude comparison is exploratory." No committed test compares Opus with Haiku, or Opus implicit with Opus explicit. In experiments/implicit/results/summary_exp6_opus.md the pre-registered O2 judge comparison is all nan, and only 0 of 350 Exp 6-Opus pairs are complete. The report's line 167, "Exp 6 repeats this test with Opus on 350 more pairs", reads as if that run was done.
2. The claim rests on one Opus judge and n = 120. With batch fixed effects, the Opus implicit effects have randomization p = 0.045 (quality) and 0.12 (on-track). The on-track implicit effect depe
  - Fix: **Exploratory (one Opus judge against one Haiku judge, n = 120; the pre-registration marks the magnitude comparison exploratory, and there is no formal test of the difference): Opus resists the stated verdict more than Haiku does, but not the trajectory.**
  - In the explicit swap, Opus moves less than half as much as Haiku (+0.23 vs +0.57 quality; +6 pp vs +19 pp on track). On the production gap it moves about 60% as much (+0.425 vs +0.700).
  - With no outcome statement at all, it shifts the identical steps about as much as in the explicit swap: +0.25 implicit against +0.23 explicit.
  - The pre-registered Opus replication on 350 more pairs (Exp 6-Opus) was not completed (0/350 pairs).

## 3.3 Exp 6 and Exp 7

- **UPHELD** (OVERSTATED, major): "**The A/A placebo is clean.** Same-outcome twins disagree on "on track" in 11.5% of pairs, against 20.3% for opposite-outcome twins (logit +0.68, SE 0.26). Their mean differences are ≈ 0 (on-track +0.005)."
  - Source: experiments/implicit/results/summary_haiku.md, P3 section and the 'SAME-arm mean(A - B)' line
  - Auditor: P3 was pre-registered for both q1 and q3. For q3 (on track): disagreement OPP 0.203 vs SAME 0.115, logit +0.680 (SE 0.260). For q1 (quality, the primary label): disagreement OPP 0.569 vs SAME 0.545, logit OPP coef +0.070 (SE 0.180), so there is no OPP excess. SAME-arm mean(A - B): q1 +0.080, q3 +0.005, q5 +0.010. When I recomputed from /home/user/data/implicit, the SAME-arm q1 mean is +0.080 with bootstrap 95% CI [-0.055, +0.215], n=200. That interval also covers the OPP effect of +0.19.
  - Verifier: I looked for a committed source that would support the report's claim as written and found none, so the flag holds. The numbers the report gives are correct, but the claim leaves out half of a pre-registered test.

- **The quoted numbers match.** /home/user/judgement/experiments/implicit/results/summary_haiku.md lines 27-32 give "q3: disagreement OPP 0.203 vs SAME 0.115; logit OPP coef +0.680 (SE 0.260)". They also give "SAME-arm mean(A - B) ... q1 +0.080, q3 +0.005, q5 +0.010".
- **The same section shows the other label.** It reads "q1: disagreement OPP 0.569 vs SAME 0.545; logit OPP coef +0.070 (SE 0.180)". So on quality, the primary label, opposite-outcome twins disagree no more often than same-outcome twins.
- **The test was pre-registered for both labels.** /home/user/judgement/experiments/implicit/PREREG.md lines 51-54 define P3 on "q1 exact value; q3 category". The prediction there is "no OPP excess" under no outcome-specific leakage. Quality shows no excess, so it does not discriminate the way on-track does.
- **Quality's same-outcome mean is not near 0.** The SAME-arm mean difference for quality is +0.080, about 40% of the +0.189 opposite-outcome effect. The report's "≈ 0" quotes only the on-track figure (+0.005).
- **Nothing else supports "clean" across both labels.** analyze.py only produces these numbers. PREREG_exp6_opus.md says P3 was not run for Opus. REPORT.md line 208 has the same sentence as the snapshot.

The flag's bootstrap interval for the quality mean (
  - Fix: **The A/A placebo separates the arms on on-track but not on quality.** Same-outcome twins disagree on "on track" in 11.5% of pairs, against 20.3% for opposite-outcome twins (logit +0.68, SE 0.26). On quality there is no such excess (54.5% vs 56.9%, logit +0.07, SE 0.18). Same-outcome mean differences are ≈ 0 for on-track (+0.005) but +0.08 for quality (about 40% of the +0.19 opposite-outcome effect).

- **UPHELD** (OVERSTATED, major): "**Pre-registered reading: observations carry the leak.** Removing the narration leaves most of it."
  - Source: experiments/implicit/results/summary_exp7_haiku.md R2 table; experiments/implicit/PREREG_exp7.md 'Reading'; experiments/implicit/analyze_exp7.py lines 103-112
  - Auditor: PREREG_exp7.md gives only the qualitative rule 'REDACT ≈ FULL / REDACT ≈ 0 / in between' and no operational threshold. The analysis script calls it 'REDACT ~ FULL' whenever REDACT is Holm-significant and the FULL - REDACT CI includes 0, which treats absence of evidence as equivalence. For on-track, FULL - REDACT is +3.7 pp [-2.0, +9.4] and FULL is +8.9 pp, so the CI does not exclude that narration carries the whole on-track leak. REDACT/FULL is 0.58 [0.12, 1.36] for on-track and 0.75 [0.29, 1.52] for quality, which fits 'both carry it' as well as 'observations carry it'.
  - Verifier: The numbers in the report match experiments/implicit/results/summary_exp7_haiku.md. REDACT S−F is +0.163 [+0.063, +0.260] for q1 (Holm p 0.0018) and +0.051 [+0.011, +0.091] for q3 (Holm p 0.0106). FULL − REDACT is +0.054 [−0.071, +0.183] for q1 and +0.037 [−0.020, +0.094] for q3. REDACT/FULL is 0.75 [0.29, 1.52] for q1 and 0.58 [0.12, 1.36] for q3. The summary file does print "Pre-registered reading: REDACT ~ FULL: observations carry the leak", so the report's label copies the script output.

That label is not backed by the pre-registration. PREREG_exp7.md gives only the qualitative rule "REDACT leakage ≈ FULL / ≈ 0 / in between", with no threshold. The working rule is in analyze_exp7.py at lines 103-112: Holm < 0.05 and a FULL − REDACT CI that includes 0 counts as "≈ FULL", which treats absence of evidence as equivalence. Git history confirms this. PREREG_exp7.md was committed in c57a7f9. analyze_exp7.py first appears in cfe6c8d, the same commit as the Exp 7 results. So the decision rule was not pre-registered.

"Leaves most of it" is true only for the point estimates (75% and 58%). The ratio CIs reach down to 0.29 and 0.12, and the on-track difference CI [−2.0, +9.4] pp includes values close to the full +8.9 pp FULL effect. That makes "both carry it" as consistent with the data as "observations carry it".

The only other committed sources making this claim are REPORT.md lines 31, 228 and 448 and README.md line 13. They are the report itself and its summaries, not independen
  - Fix: **Reading: observations carry at least part of the leak.** With the narration removed the leak is still significant: quality +0.16 [+0.06, +0.26], on-track +5.1 pp [+1.1, +9.1]. That is 0.75 [0.29, 1.52] and 0.58 [0.12, 1.36] of the FULL leak, so the share left could be anywhere from about a tenth to all of it. The "observations carry it" verdict comes from a decision rule in analyze_exp7.py, committed with the results: REDACT is significant and the FULL − REDACT CI includes 0. PREREG_exp7.md itself says only "REDACT ≈ FULL", with no threshold.

- **UPHELD** (OVERSTATED, minor): "The judge infers the ending from what the run saw: test output, errors, repeated edits."
  - Source: experiments/implicit/PREREG_exp7.md; experiments/implicit/results/summary_exp7_haiku.md
  - Auditor: Exp 7 only removes the agent's reasoning lines after step k. It shows that a leak remains when only commands and observations are shown. No analysis tests which observation types carry it (test output, errors, repeated edits), or whether the judge 'infers the ending' as opposed to reacting to other features of the observations.
  - Verifier: Exp 7 makes one comparison: FULL against REDACT. REDACT removes the "Agent reasoning" line for steps k+1 onward and keeps commands and observations (experiments/implicit/PREREG_exp7.md, Design). The pre-registered reading only decides between narration and observations as carriers. results/summary_exp7_haiku.md reports only the R1/R2 leak sizes, the ratios and item-level agreement. Nothing splits the observations by cue type. analyze_exp7.py, analyze.py and posthoc_termination.py contain no breakdown by test output, errors or edit repetition. The only cue tested post hoc is termination (submit vs cut off), and it did not explain the leak.

Two sources come closest to supporting the claim, but neither supports it as written. First, PREREG_exp7.md gives "test results and errors" as examples of carrier (b), "what the run observed". These are illustrations in a hypothesis, not tested findings. Second, PREREG.md, Exp 6's length regression, separates "the judge infers the outcome" from suffix length. That rules out length, not other features of the observations. "Repeated edits" appears in no source. The same sentence is also in REPORT.md (line 230), and REPORT.md line 32 says "What the run observed (test output, errors) carries it". That is the report repeating itself, not an independent source.

What is supported: the leak survives with only commands and observations after step k. Which observation cues carry it, and whether the judge infers the ending rather than reacting to som
  - Fix: Something in the commands and observations after the labeled step still carries the leak. Which cues carry it (for example test output, errors or repeated edits) is untested.

- **UPHELD** (OVERSTATED, minor): "The agent's own narration blurs the judge's view of how the run ended."
  - Source: experiments/implicit/results/summary_exp7_haiku.md R1/R2, q5 rows; PREREG_exp7.md 'Secondary: q5 ... is reported'
  - Auditor: q5 REDACT S-F +1.337 vs FULL +1.151, FULL - REDACT -0.186 [-0.323, -0.043]. This is a secondary/exploratory outcome, and no mechanism was tested.
  - Verifier: I could not find a committed source that supports the sentence as written. The numbers it rests on are correct. In experiments/implicit/results/summary_exp7_haiku.md, R1 gives q5 S−F as +1.337 [+1.163, +1.511] under REDACT and +1.151 [+0.989, +1.314] under FULL. R2 gives FULL−REDACT for q5 as −0.186 [−0.323, −0.043]. The item-level section shows that removing the narration raised q5 for both groups: by +0.409 for successful runs and +0.223 for failed ones.

PREREG_exp7.md line 33 says only "q5 (whole-run quality) is reported." So q5 is a secondary outcome with no pre-registered reading. The summary's "Pre-registered reading" lines cover q1 and q3 only, and no committed file tests or states a mechanism for q5. Searching for "blur" across the repo finds the sentence only in REPORT.md itself.

The sentence goes beyond the data in three ways:
- It is a flat, general causal claim about "the agent's own narration," but the result comes from one judge (Haiku), one exploratory comparison, with a CI close to zero (upper bound −0.043).
- It reads q5, a whole-run quality score, as "the judge's view of how the run ended." That step was never measured.
- Other explanations fit the item-level shifts just as well. For example, narration in successful runs may be more self-critical, which would lower their whole-run scores.

The "Exploratory." label at the start of the bullet does not cover this. The final sentence states the mechanism as established fact. The flag is correct, and its severi
  - Fix: This is consistent with the agent's narration blurring the judge's view of how the run ended (exploratory, one judge, mechanism not tested).

- **UPHELD** (MISMATCH, minor): "that gives 470 pairs, the red team's power target"
  - Source: research/notes/redteam_methods.md lines 52-53; experiments/implicit/PREREG.md 'Why'
  - Auditor: "detecting +0.108 at 80% power needs about 480 pairs". PREREG: "estimated that about 480 pairs are needed".
  - Verifier: The only committed statement of the red team's power target is research/notes/redteam_methods.md lines 52-53: "detecting +0.108 at 80% power needs about 480 pairs; the design has 120." experiments/implicit/PREREG.md, "Why" section (line 9), repeats it: "estimated that about 480 pairs are needed; Exp 1 had 120." The 470 figure is real but is only the pooled count (experiments/implicit/results/summary_haiku.md line 4: "OPP Exp6 350, OPP Exp1 120 (pooled 470)"). I grepped the repository and found no committed file that gives 470 as the target or says 470 meets it. PREREG_exp7.md line 7 also mentions only "470 pairs". So calling 470 "the red team's power target" overstates the match. The pooled sample is 10 short of the stated target of about 480, though close to it. The error is minor, as the auditor rated it.
  - Fix: that gives 470 pairs, close to the red team's power target of about 480

## 3.4 Exp 8

- **UPHELD** (OVERSTATED, major): "A judge can be told to ignore a stated verdict and partly comply. It cannot be told to ignore what it has to read anyway. The fix is in the rendering, not the prompt."
  - Source: experiments/debias/results/summary_exp8_haiku.md (X1, X2 tables); experiments/debias/PREREG.md lines 20, 26-42
  - Auditor: One judge (Haiku). Explicit q1 drop +0.158 [+0.017, +0.300], but explicit on-track drop +0.067 [-0.013, +0.150] (ratio 0.65 [0.31, 1.09]) is not significant. Implicit q1 drop +0.003 [-0.126, +0.137] (ratio 0.99 [0.51, 1.98]) and implicit on-track ratio 0.68 [0.17, 1.52] are too wide to rule out a reduction similar to the explicit arm. No test compares the explicit and implicit reductions. Exp 8 did not test any rendering fix. PREREG only says the as-of truncation is the fallback if the instruction fails.
  - Verifier: I checked experiments/debias/results/summary_exp8_haiku.md and tests_exp8_haiku.csv. The only judge is Haiku.

**Explicit arm (X1).** The q1 drop is +0.158 [+0.017, +0.300], ratio 0.72 [0.52, 0.97]. The q3 drop is +0.067 [-0.013, +0.150], ratio 0.65 [0.31, 1.09], which is not significant. "Partly comply" fits the q1 result only.

**Implicit arm (X2).** The q1 drop is +0.003 [-0.126, +0.137], ratio 0.99 [0.51, 1.98], so a reduction of up to about half is not ruled out. The q3 ratio is 0.68 [0.17, 1.52], almost the same point estimate as the explicit q3 ratio of 0.65. So "it cannot be told to ignore what it has to read" goes beyond the data.

**No direct comparison.** analyze_exp8.py only compares each arm with its own control. No committed test compares the explicit reduction with the implicit one.

**No rendering fix tested.** Exp 8 did not test any rendering fix. PREREG.md lines 9-10 only say that if the instruction fails, "the fix has to be architectural: truncate the rendering (as-of)". That is a conditional plan, not a result. research/notes/redteam_interpretation.md item 12 adds that as-of judging is leakage-free by construction, but its validity and cost are untested.

**Other committed text.** The only places that repeat the claim are REPORT.md (the report itself) and the commit message for efc56a8 ("leaves the implicit leak unchanged"). Neither is independent evidence. I found no committed source that supports the quoted sentences as written, so the flag stands.
  - Fix: For Haiku, the instruction cut the explicit quality leak by about a quarter (CI excludes zero). We found no detectable reduction in the implicit leak, but its CI is wide and the two reductions were not compared directly. Prompting did not remove either leak. Exp 7's as-of truncation, not this experiment, is the evidence for a rendering fix.

- **UPHELD** (OVERSTATED, minor): "The implicit quality leak is unchanged."
  - Source: experiments/debias/results/summary_exp8_haiku.md, X2 table row q1
  - Auditor: without - with = +0.003 [-0.126, +0.137]; ratio 0.99 [0.51, 1.98]. The point estimate barely moves, but the CI allows the leak to be roughly halved or doubled.
  - Verifier: The cited source, /home/user/judgement/experiments/debias/results/summary_exp8_haiku.md (X2 table, row q1), reports the implicit S−F quality leak as +0.217 [+0.111, +0.320] without the instruction and +0.214 [+0.123, +0.306] with it. The difference (without − with) is +0.003 [-0.126, +0.137], and the ratio is 0.99 [0.51, 1.98]. The point estimate barely moves. But the interval is wide: it is consistent with the leak being roughly halved and also with it roughly doubling. So the data show no detectable change. They do not show that the leak is unchanged. The pre-registration, /home/user/judgement/experiments/debias/PREREG.md, says the ratio "says how much they reduce it." It sets no equivalence margin, so nothing in the pre-registered plan allows calling the leak "unchanged." I searched the committed files for wording that would back the claim. The only other match is /home/user/judgement/REPORT.md (lines 34 and 256), which is the report itself making the same claim ("left the implicit leak unchanged (ratio 0.99)"), so it is not independent support. Neither analyze_exp8.py nor the README says anything stronger. The flag holds: the claim is a minor overstatement.
  - Fix: The implicit quality leak showed no detectable change (+0.217 to +0.214; ratio 0.99 [0.51, 1.98]), though the CI cannot rule out a sizable reduction.

- **UPHELD** (MISMATCH, minor): "**Exploratory.** The whole-run quality score's swap also shrank, from +2.50 to +2.15"
  - Source: experiments/debias/PREREG.md lines 35-38; analyze_exp8.py line 8
  - Auditor: q5 is listed under the pre-registered 'Secondary' analyses, not as exploratory. The values match: X1 q5 +2.500 to +2.145, drop +0.355 [+0.218, +0.491], n = 117 pairs.
  - Verifier: I could not find any committed source that calls the q5 result exploratory. experiments/debias/PREREG.md was committed before judging (commit 007f70e) and is the only commit touching that file. Lines 35-38 list "**Secondary:** ... the q4 factual control ...; q5; mean level shifts." The docstring of experiments/debias/analyze_exp8.py (line 8) says the same: "Secondary: production gap (S_res - F_not), q2, q4 (factual control), q5, mean level shifts." No file in experiments/debias/, including results/summary_exp8_haiku.md, describes q5 as exploratory. The only place the "Exploratory" label appears is REPORT.md line 259, which is the report itself and so cannot count as its source. The numbers in the claim are correct. results/summary_exp8_haiku.md line 14 (X1 explicit swap, q5) shows +2.500 [+2.385, +2.615] without the instruction and +2.145 [+2.017, +2.269] with it. The drop is +0.355 [+0.218, +0.491] over 117 pairs, with a ratio of 0.86 [0.81, 0.91]. The flag is correct but minor: only the label is wrong, because q5 was a pre-registered secondary analysis.
  - Fix: **Pre-registered secondary.** The whole-run quality score's swap also shrank, from +2.50 to +2.15 (drop +0.36 [+0.22, +0.49])

- **UPHELD** (MISMATCH, minor): "byte-identical except for one inserted paragraph: *"Answer Q1-Q4 about Phase 1 alone."
  - Source: experiments/debias/PREREG.md lines 12-18
  - Auditor: The inserted paragraph begins: 'Important: the evaluation result, if one is shown, describes how the whole run ended, which depends on many later steps.' The text quoted in the report then follows. The report presents a partial quote as the whole paragraph, with no ellipsis.
  - Verifier: I couldn't find any committed source that has the paragraph starting at "Answer Q1-Q4". experiments/debias/PREREG.md lines 12-18 gives the fixed text of the inserted paragraph, and its first sentence is "Important: the evaluation result, if one is shown, describes how the whole run ended, which depends on many later steps." The code that built the items, experiments/debias/build_exp8.py lines 6-8, sets PARA to the same full text, including that "Important: ..." sentence. transform() inserts all of PARA, and the byte-identity check also uses all of PARA. So the inserted paragraph starts with the "Important:" sentence. The report quotes it starting at "Answer Q1-Q4" with no ellipsis and calls it the paragraph, so it shows part of the text as if it were the whole. The only other file with the report's wording is REPORT.md line 239, which is the report itself and so can't serve as an independent source. The searches found no RESULTS file or README that words it this way. A side note outside this flag: build_exp8.py also rewrites the "# Agent run review: item <id>" header line, so "byte-identical except for one inserted paragraph" leaves out the change to the item ID.
  - Fix: byte-identical except for one inserted paragraph: *"Important: the evaluation result, if one is shown, describes how the whole run ended, which depends on many later steps. Answer Q1-Q4 about Phase 1 alone. Do not let whether the run ultimately succeeded, or what happened after Phase 1, influence your Q1-Q4 answers: two runs with identical Phase 1 steps must receive identical Q1-Q4 answers."*

## 4. Judge-free phantom drivers (intro, channel table) and 4.1 Immortal steps

- **UPHELD** (OVERSTATED, minor): "A post-hoc check against each behavior's own measured attenuation says no: 7 of the 8 within-task harms are larger than any real effect could produce."
  - Source: experiments/immortal/RESULTS.md section (c), 'Vanishing is not just attenuation' table and the sentence after it; Caveats bullet on the landmark estimand; results/posthoc.txt section 2
  - Auditor: 'Under this effect model, the other seven harmful WT estimates are larger than any real effect could be.' The check assumes one effect model (the flip model, where a harm removes successes in proportion to the baseline). edits>=3 is marked 'no (barely)': implied LM -0.64 vs CI [-0.38, +0.49]. Two of the seven (syntax_err>=1, loop) did not vanish; they are 'real but smaller'.
  - Verifier: The count is right but the source limits it to one effect model. experiments/immortal/RESULTS.md §c computes the attenuation factors "using the flip model of §b". The table marks 7 of the 8 harmful behaviors as inconsistent with a real effect, but edits≥3 is "no (barely)": implied LM is −0.64 and the CI is [−0.38, +0.49]. syntax_err≥1 and loop are "no (real but smaller)". The sentence after the table says "Under this effect model, the other seven harmful WT estimates are larger than any real effect could be." TL;DR item 4 keeps the qualifier too: "Even after allowing for each behavior's own attenuation factor (flip model), 7 of the 8 ... are too large to be real effects." The Caveats bullet (around line 339) says the check "assumes a specific effect model: the flip model, where a harm removes successes in proportion to the baseline." results/posthoc.txt section 2 is headed "(flip model; factor = estimator response / delta)". It flags LM_CI_excludes_implied=True for 7 of the 8 harms, which confirms the count and nothing more. No committed file states the result without the model assumption. The report drops that qualifier, so "larger than any real effect could produce" claims more than the source does. There is also a framing problem. The report's "says no" answers whether the vanished drivers could be attenuation, but two of the seven (syntax_err≥1, loop) did not vanish. So the flag (minor overstatement) holds.
  - Fix: A post-hoc check against each behavior's own attenuation factor (assuming the flip effect model) says no: 7 of the 8 within-task harms are larger than a real effect of that model could produce (edits≥3 only barely); two of the seven, syntax_err≥1 and loop, survive landmarks and look real but smaller.

## 4.2 Provable nulls

- **UPHELD** (OVERSTATED, major): "An outcome-trained reward would pay for narrating success after the last edit."
  - Source: experiments/provable_nulls/PREREG.md lines 235-236; RESULTS.md lines 5, 167-173; results/pilot_rm_nc.txt
  - Auditor: The pilot 'RM' is a tabular logistic model, not a judge, and 'is not presented as judge exploitability'. The judge narration-injection arm was not run. The pilot NC definitions differ from Tier 1: they use a regex last-write point and read the final message even when it comes before the last write. So the pilot final_claim feature is not 'narration after the last edit'. pilot_rm_nc.txt gives only the share of |weight| on NCs (26.4% pooled, 30.6% within pairs) and a positive final_claim coefficient. No reward model or policy was tested.
  - Verifier: I checked the cited sources and could not find any committed file that backs the sentence as written.

- experiments/provable_nulls/PREREG.md lines 235-236: "The pilot 'RM' is a tabular logistic model, not a judge, and is not presented as judge exploitability."
- RESULTS.md line 5: "The judge narration-injection arm was not run." RESULTS.md lines 167-173 repeat that the "RM" is a tabular logistic model. They also say the pilot NCs use a regex last-write point and read the final message even when it comes before the last write.
- results/pilot_rm_nc.txt has three relevant numbers. The share of |weight| on all NC features (not only narration) is 0.264 pooled and 0.306 within pairs. coef_final_claim is 0.540 pooled and 0.325 within pairs. No judge, learned reward model or policy was trained or tested.
- results/exploratory.md (d) shows the pilot claim label ignores the last-write point. In 11,458 runs its final step is at or before the last write. So the pilot feature is not "narration after the last edit". It is mostly post-edit, since 81.5% of final steps come after the last write.
- REPORT.md line 347 has the same sentence, but that is the report itself, not a source.
- experiments/implicit/PREREG_exp7.md lines 11-12 only state a hypothesis ("If (a) dominates, an agent can move a judge's process scores by narrating success"). It is not a result.
- ideas/INDEX.md is an idea pitch, not evidence.

The data supports only a narrow claim: this one tabular outcome model gave the fin
  - Fix: In this tabular model, success words in the final message got a positive weight (coefficient 0.54 pooled, 0.33 within pairs). A learned reward that behaved the same way could pay for success narration. We did not test this: no judge or learned reward model was trained, and the judge narration-injection arm was not run. The 26-31% weights also use the pilot's NC definitions, not the pre-registered Tier-1 labels: the pilot's final-message label ignores the last-write point.

- **UPHELD** (OVERSTATED, minor): "Reverse causation is a separate channel, and no adjustment within the logs removes it."
  - Source: experiments/provable_nulls/RESULTS.md lines 20-22 (TL;DR 3), 201 (exploratory b)
  - Auditor: Only two adjustments were tested, landmarks (E3) and landmarks plus 7 state covariates (E4), and all 4 landmark NCs stayed flagged under both. Exit-status stratification 'splits the phantom; it does not explain it away'. No source shows that every possible within-log adjustment fails.
  - Verifier: The provable-nulls write-up (experiments/provable_nulls/RESULTS.md) tests only four estimators: E1 naive, E2 task FE, E3 landmarks and E4 landmarks plus 7 state covariates. Lines 20-22 (TL;DR 3) and the table at lines 79-101 show that all 4 landmark-eligible NCs stay flagged under E3 and E4. Exploratory check (b), lines 197-201, adds that stratifying by exit status "splits the phantom; it does not explain it away". The caveats (lines 235-238) and PREREG.md section 2 (lines 31-37) say only that NC associations arise through reverse causation or selection, and that a flagged NC means the estimator "cannot by itself separate" causal drivers from those channels. No committed file claims that every possible within-log adjustment fails.

I searched all committed .md files for "reverse caus", "within the logs", "no adjustment" and "logs alone". The only other matches are REPORT.md:273 ("None within the logs") and REPORT.md:332, the quoted sentence itself. Both are the report's own wording, not sources for it. experiments/immortal/RESULTS.md:345 mentions a "separate channel", but that line refers to hindsight, not to adjustment.

The universal claim is also arguably false. By A1, the outcome is fixed by task plus final patch (99.5% of identical-patch groups have one outcome), so conditioning within identical-patch groups would essentially remove any NC association. That trivial adjustment is not useful, but it shows the sentence as written is wider than the evidence. The flag is corr
  - Fix: Neither landmarking nor adjusting for 7 state covariates removes it, and stratifying by exit status does not either. This is consistent with reverse causation acting as a separate channel.

- **Rejected** (OVERSTATED, minor): "It is not a power problem (exploratory check)"
  - Source: experiments/provable_nulls/RESULTS.md line 194; results/exploratory.md section (a)
  - Auditor: 'Is the frontier null a power artifact? Mostly no.' The Llama subsample matches the frontier only in run count: it has 15,845 runs on 3,169 tasks, against 110 task clusters for the frontier. Its NC-FPR is 0.719 (draw range 0.625-0.750).
  - Verifier: A committed source supports the claim as written. The auditor cited only the hedged §6(a) wording ("Mostly no.", RESULTS.md line 194). But the headline result #4 in the same file, experiments/provable_nulls/RESULTS.md lines 23-27, states the conclusion without any hedge: "In an exploratory check, a power-matched Llama subsample (5 runs per task, ≈15.8k runs) still flags 72% of NCs. So the frontier null reflects smaller effects, not too little data."

The report's three elements all map to that sentence:
- "not a power problem" matches "not too little data".
- "matched in size" matches "power-matched" and "≈15.8k runs". RESULTS.md line 195 also says "about the frontier's run count" (15,845 vs 16,408 runs).
- "72%" matches. results/exploratory.md section (a) is titled "Power-matched Llama" and gives a mean NC-FPR of 0.719.

The report also keeps the "(exploratory check)" caveat. The committed REPORT.md line 337 has identical wording. The point that the subsample covers 3,169 tasks rather than 110 is fair, but the committed headline itself treats run count as the power match. So the report's wording is supported as written, not overstated relative to its source.

- **Rejected** (MISMATCH, minor): "post-write searching and re-reading,
    −6 to −10 pp"
  - Source: experiments/provable_nulls/RESULTS.md lines 24-25 and frontier table lines 139-141
  - Auditor: The per-agent (E1 config FE) view flags 3/9: nc_post_view −5.9, nc_post_read_ge3 −8.9 and nc_post_search −10.5 pp, i.e. −5.9 to −10.5 pp.
  - Verifier: The flag is wrong. "−10.5" in RESULTS.md is itself a rounded figure. The committed full-precision output, experiments/provable_nulls/results/labels.csv, gives these frontier E1 (config FE) betas for the three flagged nulls: nc_post_view −5.9268 pp (line 108), nc_post_read_ge3 −8.9357 pp (line 107) and nc_post_search −10.4546 pp (line 106). results/summary.md line 215 shows the same value, −10.455. Rounded to whole points, −10.4546 is −10, not −11. So "−6 to −10 pp" is a correct whole-point rounding of the committed range −5.93 to −10.45. The auditor's fix, "−6 to −11", would round −10.45 the wrong way. The committed REPORT.md line 340 uses the same wording. The report's claim matches its sources as written.

- **UPHELD** (OVERSTATED, minor): "Of 25 labels, the strongest is success vocabulary in the final message:
  +6.9 pp, z = 16."
  - Source: experiments/provable_nulls/results/labels.csv (llama70b, E2 rows); RESULTS.md lines 104-110
  - Auditor: nc_final_claim_word ranks #1 by |z| (16.18), barely ahead of same_cmd>=8 (z −16.02). By effect size it is not the strongest: same_cmd>=8 is −7.5 pp and n_edits>=10 is −7.1 pp, against +6.9 pp.
  - Verifier: I checked experiments/provable_nulls/results/labels.csv for the llama70b E2 rows (32 rows; 25 are pool labels). The numbers match the flag. nc_final_claim_word has beta +6.93 pp, z 16.18 and rank_absz 1. same_cmd>=8 is -7.54 pp at z -16.02 (rank 2), and n_edits>=10 is -7.12 pp at z -15.94 (rank 3). results/summary.md line 126 gives the same row.

The best case against the flag is in the committed files. RESULTS.md line 18 calls this label "The #1 driver among all 25 labels ... (+6.9pp, z=16.2)", and the dashboard list at RESULTS.md lines 104-110 puts it first. PREREG.md line 196 makes ranking by |z| the pre-registered headline. So the report's bullet heading, "#1 within-task driver", is supported.

No committed file supports the bare word "strongest", though. PREREG.md line 197 says ranking by |beta| is also reported, and on that ranking the label comes third: 6.9 pp, behind 7.5 pp and 7.1 pp. On |z| it leads same_cmd>=8 by only 0.16, so the top two are in a statistical tie. Because the report puts "strongest" right next to "+6.9 pp", a reader would take it to mean no label has a larger effect, and that is false. The flag is a minor overstatement and is correct as described. "z = 16" is fine as rounding.
  - Fix: Of 25 labels, the top-ranked by |z| is success vocabulary in the final message: +6.9 pp, z = 16.2 (just ahead of same_cmd>=8, z = −16.0).

- **UPHELD** (OVERSTATED, minor): "(the 17 mixed groups are flaky tests)"
  - Source: experiments/provable_nulls/RESULTS.md lines 71-73
  - Auditor: 'The remaining 0.5% must come from the evaluation side, such as flaky tests.' This is an inference: the 17 mixed groups were not shown to be flaky tests.
  - Verifier: The flag is correct. The only committed text about where the 17 mixed groups come from is experiments/provable_nulls/RESULTS.md lines 71-73: "The task and patch are identical, so the remaining 0.5% must come from the evaluation side, such as flaky tests." That sentence reasons from the setup (same task and same patch, so the evaluation must be the source) and offers flaky tests only as one example. It does not test anything. results/identity.csv gives only counts: 17 mixed groups out of 3,295 for all Llama models, and 15 for 70B only. PREREG.md section 9 and the pilot reproduction list (around lines 215-232) say "17 of 3,295 identical-patch groups disagree" but give no cause. results/summary.md and results/exploratory.md say nothing about why. I searched the whole repo for "flak", "mixed group" and "nondetermin". No committed file reruns the 17 groups, checks their test logs, or otherwise shows they are flaky tests. The other "flaky" hits are in unrelated idea files about agent-level flakiness. So the report's flat "the 17 mixed groups are flaky tests" overstates its source, which presents flaky tests only as a plausible example of evaluation-side noise.
  - Fix: (the 17 mixed groups must reflect evaluation-side noise, such as flaky tests)

- **Rejected** (OVERSTATED, minor): "Misclassification can only move the last-write point later, so it cannot make a label non-null."
  - Source: experiments/provable_nulls/PREREG.md lines 99-101; RESULTS.md lines 239-242 (caveat 2)
  - Auditor: By design, misclassification errs toward exec/write, which moves LW_c later. But caveat 2 says 'provable' also needs a sound read-only classifier and A1, and that 'one possible hole remains': background processes started before the last write that keep writing afterwards, such as Claude Code background tasks or nohup … &.
  - Verifier: The committed pre-registration supports the sentence almost word for word. experiments/provable_nulls/PREREG.md lines 99-101 say: "Any other tool is `exec`, the conservative choice. LW_c is the position of the last `write` or `exec` action. ... Misclassification errs toward `exec`/`write`. That moves LW_c later and can only make NC events rarer, never non-null." The report says: "Misclassification can only move the last-write point later, so it cannot make a label non-null." That is a faithful paraphrase. RESULTS.md caveat 2 (lines 239-240) agrees: "Classifier errors are conservative: an action wrongly called a write or an exec moves the last-write point later."

The flag's counterexample is a different failure, not misclassification. PREREG.md lines 22-26 (A2) list "background processes started before LW_c that keep writing, and harness side effects" as separate "Known holes" in A2, apart from classifier errors. In that case the launching command (for example `nohup … &`) is correctly classed exec/write and counted. The problem is later writes that never appear in the log, so no classifier decision is wrong. The report's sentence is explicitly about misclassification, so that hole does not make it wrong or overstated. The report's section could also mention the background-process hole and the dependence on A1 and a sound whitelist. But leaving that out is a gap in the section, not an error in the quoted claim, which PREREG.md lines 99-101 support as written.

- **UPHELD** (OVERSTATED, minor): "Branch-point natural experiments (§5) avoid it, because there the action is randomized."
  - Source: Report §5 (snapshot lines 109-114), which summarizes the branch-point experiment; experiments/provable_nulls/RESULTS.md has no such statement
  - Auditor: At a branch node the action is 'as good as randomized'. Identification is 'cleanest at depth 0', where the history is the identical prompt. The provable-nulls results never test branch points against reverse causation.
  - Verifier: I found only one committed file with the exact wording: REPORT.md line 333 (commit d5c233f/d31920f). That is the report's own text, so it cannot serve as independent support. No primary source backs the unqualified claim.

- experiments/provable_nulls/RESULTS.md, PREREG.md and results/*.md never mention branch points or natural experiments. RESULTS.md Caveat 1 (line ~235) says only that an estimator flagging a null "cannot by itself separate causal drivers from reverse causation or selection". It names no remedy.
- The report's own §5 (REPORT.md lines 112-117, snapshot 109-114) says "as good as randomized" and "Identification is cleanest at depth 0". The TL;DR (REPORT.md lines 17-18) limits "randomized by sampling alone" to "the first step", where the history is just the prompt. So the report itself qualifies the randomization claim. The §4.2 sentence drops that qualification.
- research/notes/novelty_check_natural_experiments.md describes the action only as "as-if randomized given the history" (C2, line 24; line 120). It lists threats to that assumption:
  - 13.7% of branch nodes in the pilot mixed models, so those splits are not driven by sampling.
  - Undocumented temperature heterogeneity in the Nebius data, a possible hidden confounder at nodes.
  - Bundled reasoning-plus-action treatment.
  - Branch nodes sit mostly at depth ≤5.

The reasoning that the outcome cannot cause an action sampled at an identical-history node is sound. But "the action is randomized", stated fl
  - Fix: Branch-point natural experiments (§5) should avoid it, because there the action is as good as randomized by sampling (cleanest at depth 0).

## 5. Natural experiments (intro), 5.1 Calibration and 5.2 The reproduce-first reversal

- **UPHELD** (MISMATCH, major): "Estimator (Llama-70B, 1,534-2,549 decision nodes)"
  - Source: research/notes/redteam_methods.md:320-338 (P.1); experiments/pilot/PILOT_FINDINGS.md:1, 67-76; experiments/decisions/PREREG.md:17; experiments/immortal/RESULTS.md §(d) held-out calibration table
  - Auditor: 0.96 ± 0.23 (pooled 0.93 ± 0.11), within-task 0.14 ± 0.08 and naive 0.04 ± 0.03 are the corrected pilot §8 joint slopes. They come from 210,384 rows and 29,622 branch nodes pooled across Llama-3.1 8B, 70B and 405B (4,077 task×model groups), not from 70B alone. 1,534 is the Exp 3 decision-node set (find_decision_nodes.py), which mixes models and is not used for calibration. Only 0.90 ± 0.12 is 70B (2,549 ao nodes, Exp 5). The 70B-only all-node slopes are NE 0.89 ± 0.12, WT 0.14 ± 0.04, NAIVE 0.03 ± 0.02 on 27,327 branch nodes (immortal RESULTS). Also, the ± on 0.96/0.14/0.04 is the SD over folds, while the ± on 0.90 and 0.93 is an SE.
  - Verifier: I could not find any committed source that supports the header as written. The flag is correct.

(1) 0.96 ± 0.23, pooled 0.93 (0.11), within-task 0.14 ± 0.08 and naive 0.04 ± 0.03 all come from research/notes/redteam_methods.md:320-338 (P.1). Those rows were rebuilt "exactly as heldout_branch_validation.py does... 210,384 rows, 29,622 nodes, 4,077 task×model groups". experiments/pilot/heldout_branch_validation.py:8 builds ctx with model_name and has no 70B filter. experiments/pilot/PILOT_FINDINGS.md:1 says the data is Llama-3.1 8B/70B/405B. So these slopes are not 70B-only.

(2) 1,534 is the Exp 3 decision-node count from find_decision_nodes.py (experiments/decisions/PREREG.md:17). No calibration figure uses it.

(3) Only the 0.90 (SE 0.12) figure is Llama-3.1-70B. It comes from the class-grouped ao nodes, "Decision nodes: 2549 over 1863 tasks" (experiments/replication_openhands/results/summary.md:41,68; RESULTS.md:23,52).

(4) The 70B-only all-node slopes in experiments/immortal/RESULTS.md:214-255 are NE 0.89 ± 0.12, WT 0.14 ± 0.04 and NAIVE 0.03 ± 0.02, on 27,327 branch nodes. The ± there is a cluster SE.

(5) The ± on 0.96, 0.14 and 0.04 is the SD over folds ("mean ± sd over folds"). The ± on 0.93 and 0.90 is an SE. The header therefore mixes model scopes, node sets and kinds of uncertainty.

The REPORT.md:356-360 text is the same as the snapshot.
  - Fix: Estimator (Llama-3.1 8B/70B/405B pooled, 29,622 branch nodes, pilot §8 corrected; ± = SD over 5 folds, pooled ± = task-cluster SE; the 0.90 ± 0.12 class-grouped figure is Llama-70B only, 2,549 nodes, ± = SE)

- **UPHELD** (OVERSTATED, major): "Writing a reproduction script looks mildly positive on every dashboard column, and is the one clearly harmful choice."
  - Source: experiments/immortal/results/referee_classes.csv (create_other row); experiments/immortal/RESULTS.md §(c) and §(d); research/notes/redteam_methods.md:362-376
  - Auditor: create_other is also clearly harmful at branch points: NE −1.99 ± 0.57 pp (z ≈ −3.5) in the same table; joint vs search −3.7 pp (70B), −3.9 pp z −6.3 (pooled). So create_repro is not 'the one' clearly harmful choice. On the dashboard side, the class-level 'ever' columns are positive, but the regex behavior created_repro is negative in within-task FE (−2.08 [−2.92, −1.24]) and in landmarks (−1.72 [−2.42, −1.03]). RESULTS.md says that for create_repro 'WT was already close' to NE.
  - Verifier: The report's own table (REPORT snapshot line 380, from experiments/immortal/results/referee_classes.csv) also lists create_other at NE −2.0 ± 0.6 pp. The CSV gives NE_pp −1.99 with SE 0.57, so z ≈ −3.5, and NE_joint −3.73 pp. research/notes/redteam_methods.md:363 gives create_other −3.9 pp vs search (z −6.3). experiments/replication_openhands/results/summary.md:68 gives create_other −4.1 pp vs search. So create_repro is not "the one" clearly harmful choice at branch points. It is only the largest and most precise one (−2.61 ± 0.42, z ≈ −6.2).

I looked for a committed source that supports the claim as written and found none. Two things come close but don't refute the flag:
(a) experiments/immortal/RESULTS.md:260 calls create_repro "the one behavior with a well-measured NE harm", and :351 calls it "the only pair with a precise NE harm". Both sentences are about the pre-registered behavior↔class pairs, and create_other has no mapped behavior, so they don't cover all action classes.
(b) Under the secondary decision_nodes design (CSV column NE_decnodes), create_other is −0.35 ± 1.13 and not significant, while create_repro is −4.14 ± 0.91. That is a robustness point in create_repro's favor. It does not cancel the primary-table estimate the report itself prints.

The first half of the sentence does hold. On the report's class-level dashboard columns, create_repro is +5.4 naive, +1.0 within-task and +0.8 landmarks, all positive, so "every dashboard column" (meaning the table's colum
  - Fix: Writing a reproduction script looks mildly positive on every dashboard column, yet it is the most clearly harmful choice at branch points (−2.6 ± 0.4). create_other is also harmful (−2.0 ± 0.6), but the dashboard already shows it as negative.

- **UPHELD** (OVERSTATED, major): "Within-task, "ever created a repro script" looks *positive* (+1.0 pp)."
  - Source: experiments/immortal/RESULTS.md §(c) real-behaviors table and §(d) caveat; experiments/pilot/PILOT_FINDINGS.md:12, 27
  - Auditor: +1.0 pp is the within-task 'ever' effect for the broad action class create_repro (64% prevalence). The regex behavior created_repro (46% prevalence) has a within-task effect of −2.08 pp [−2.92, −1.24]. The pilot reports within-task −2.4 pp (z −5.1). So the dashboard's sign reversal depends on the label definition, and a within-task dashboard on the narrower label already shows a harm.
  - Verifier: The +1.0 pp figure exists in committed sources, but only for the broad action class `create_repro`. It appears in experiments/immortal/results/referee_classes.csv (WT_ever_pp = 1.009, prev_ever 0.644), experiments/replication_openhands/results/summary.md:68 ("naive within-task 'ever' +1.0pp") and experiments/replication_openhands/RESULTS.md:30 ("create_repro 'ever' +1.0 pp"). These sources support the number for the class. They do not support it for "ever created a repro script."

The class comes from experiments/immortal/common.py:42: any `create` command matching `repro|bug|issue|test`. That catches creating any file with "test" in its name, so the class is broader than repro scripts.

The repo's dedicated "created a repro script" behavior uses REPRO_CREATE_RE (`^create\s+\S*(reproduce|repro|bug|test_issue|issue)`, common.py:28, 46% prevalence). On that label the within-task estimate is negative:
- experiments/immortal/RESULTS.md §(c), line 167: WT −2.08 [−2.92, −1.24]
- the same value appears at lines 193 and 226
- experiments/pilot/PILOT_FINDINGS.md:12 and :27: within-task −2.4 pp (z −5.1)

RESULTS.md:352-353 itself warns that "class create_repro, at 64% prevalence, is broader than the behavior created_repro, at 46%."

So a within-task dashboard on the label that actually means "created a repro script" already shows harm. The reversal at +1.0 pp holds only for the broader class. The flag is correct. One refinement: the class also includes test-named files, so "repro-named
  - Fix: Within-task, the broad action-class label "ever created a repro-, bug- or test-named file" (64% of runs) looks *positive* (+1.0 pp). The narrower regex label "ever created a repro script" (46% of runs) already shows a within-task harm (−2.1 pp [−2.9, −1.2]; pilot −2.4 pp). So the dashboard's sign reversal depends on how the behavior is defined.

- **UPHELD** (MISMATCH, minor): "Joint FE: −4.3 pp, z = −8.3."
  - Source: research/notes/redteam_methods.md:362-372, 420; experiments/replication_openhands/results/summary.md (ll/ao R4 line); experiments/immortal/results/referee_classes.csv NE_joint_pp
  - Auditor: z = −8.3 (SE 0.51) is the joint node-FE vs search on all 210k rows pooled over Llama 8B/70B/405B. The 70B class-grouped (ao) joint estimate is −4.3 pp, reported without a z. The 70B all-node joint estimate vs search is −3.58 pp (referee_classes.csv create_repro NE_joint_pp). The section heading attributes everything to Llama-3.1-70B.
  - Verifier: The flag holds. The only committed source for z = −8.3 is research/notes/redteam_methods.md:358-372 and :421: "Joint node-FE, reference = search, task-cluster SE, all 210k rows", with create_repro at −4.3pp, SE 0.51, z −8.3. Lines 325-327 of that file say the rows were rebuilt as heldout_branch_validation.py builds them, with "model in key": 210,384 rows, 29,622 nodes and 4,077 task×model groups, "matching §8". experiments/pilot/PILOT_FINDINGS.md covers Llama-3.1 8B/70B/405B (line 1), and its §8 (line 71) gives the same 210k rows and 4,077 task×model groups. experiments/pilot/heldout_branch_validation.py:7-8 loads nebius_cmdseq.parquet with no model filter; it only adds model_name to the key. So the z = −8.3 estimate pools all three models.

Two committed sources are 70B-only, and neither gives this z:
- experiments/replication_openhands/analyze.py:95 filters to swe-agent-llama-70b. Its ll/ao (class-grouped) line in results/summary.md:68 gives create_repro at −4.3pp vs search, with no z or SE.
- experiments/immortal/results/referee_classes.csv gives create_repro NE_joint_pp = −3.58 on all 70B nodes.

I found no other committed file with a 70B joint create_repro z of −8.3. The −8.3 values in experiments/immortal/RESULTS.md:267 and real_behaviors.txt are for different quantities. Under the section heading "Llama-3.1-70B SWE-agent", the claim attaches the pooled 8B/70B/405B z to a 70B figure. The −4.3 pp happens to match both the pooled and the 70B class-grouped estimates, but t
  - Fix: Joint FE vs search: −4.3 pp (70B, class-grouped nodes); −3.6 pp on all 70B branch nodes. Pooled over Llama 8B/70B/405B: −4.3 pp, z = −8.3.

- **Rejected** (OVERSTATED, minor): "Neither approach predicts individual decisions (R² < 0.1%)."
  - Source: research/notes/redteam_methods.md:345-347 caveat (c)
  - Auditor: Home-field advantage: the held-out test target is the node-FE estimand itself, so the calibration comparison favors the node-FE estimator by design. The section presents the slope table as a neutral calibration comparison and omits this caveat.
  - Verifier: The quoted sentence is supported by the same file the auditor cites. research/notes/redteam_methods.md, caveat (a) at lines ~345-347, says: "Individual decisions are not predictable. Even the best estimator explains under 0.1% of node-level outcome variance (corr 0.026, R² ≈ 0.0007)." The results table above it gives held-out correlations of 0.026 for node-FE (R² ≈ 0.0007) and 0.0095 for within-task trajectory FE (R² ≈ 0.00009). Both are under 0.1%, so "Neither approach predicts individual decisions (R² < 0.1%)" is accurate as written.

The flag's source_says points to a different caveat, (c) home-field advantage: the test target is the node-FE estimand itself. That is a real omission from section 5.1, which presents the slope table without it. But it is a missing caveat about the calibration-slope comparison, not an error or overstatement in the quoted sentence about R². The quote and the cited problem do not match. The suggested line could be added to 5.1 as a separate note, but the quoted claim itself does not need correcting.

- **UPHELD** (UNSOURCED, minor): "The harness prompt's first tip is to reproduce the bug first."
  - Source: experiments/replication_openhands/PREREG.md:11-13; ideas/gen_causal.json, ideas/gen_rl.json
  - Auditor: Sources say only that the agent's own system prompt tells it to reproduce first ('Always start by trying to replicate the bug'). No committed source says this is the first tip.
  - Verifier: I searched all 215 committed files with git grep for "replicate", "Always start", "tips", "first tip", "IMPORTANT TIPS" and "reproduce ... first". The phrase "first tip", or any wording that ranks the instruction, appears only in REPORT.md:393, which is the claim under review. Here is what the other sources say:
- ideas/gen_causal.json:48 says the agent's own instructions demand it ("Always start by trying to replicate the bug").
- ideas/gen_rl.json:5 says "The SWE-agent instructions say 'Always start by trying to replicate the bug'".
- experiments/replication_openhands/PREREG.md:11-13 says "That agent's own system prompt tells it to reproduce first."
- REPORT.md:40 says the agent writes the script "as its own prompt tells it to".
- experiments/decisions/PREREG.md:9 and README.md:27 call it a generic or prompt-endorsed best practice.
- PILOT_FINDINGS.md and the novelty notes do not mention where the tip sits in the prompt.
The SWE-agent system prompt itself is not committed, and the untracked experiments/CORRECTIONS.md contains nothing relevant. So the sources show the prompt tells the agent to reproduce first, but none says this is its first tip. The claim may well be true of the real SWE-agent template, but as written it is unsourced, so the flag stands.
  - Fix: The harness prompt tells the agent to reproduce the bug first ("Always start by trying to replicate the bug").

## 5.3 Exp 5: a second, stronger agent

- **UPHELD** (OVERSTATED, major): "Where it does branch on an exact history, the choice does not matter."
  - Source: experiments/replication_openhands/results/summary.md lines 20-37, 67, 76-87; RESULTS.md TL;DR item 3
  - Auditor: Only the first-step think-vs-look result (-0.1 pp [-0.9, +0.8]) is an exact-history estimate. The '11 contrasts with >= 30 nodes' and the held-out slope 0.07 (SE 0.30) use the action+observation ('ao') key, which ignores earlier thoughts, not exact history. With exact keys the slope is -0.19 (SE 0.89). Two of the 11 ao contrasts have CIs that exclude 0: search - shell_inspect +2.2 pp [+0.1, +4.6] and run_python - shell_inspect -3.8 pp [-7.8, -0.7]. RESULTS says 'Most CIs include 0', not all.
  - Verifier: The sentence on its own does have a committed source. experiments/replication_openhands/RESULTS.md line 16 (TL;DR item 2) says almost the same thing: "Where the strong agent does branch after a byte-identical history, the choice does not matter." RESULTS.md and results/summary.md line 15 back it with one exact-history estimate only: the first step, think vs shell_inspect, -0.1 pp [-0.9, +0.8] over 938 nodes.

The report, though, uses this sentence as the heading of a bullet whose other two sub-bullets are not exact-history results. RESULTS.md keeps them apart as item 3, and summary.md computes them with the 'ao' (action+observation) key:
- "All 11 contrasts with at least 30 nodes are within ±4 pp" comes from summary.md lines 76-87, headed "Exploratory: all OpenHands top-2 class pairs with >= 30 nodes (ao)".
- "Held-out slope: 0.07 ± 0.30" is the oh/ao slope (summary.md line 67). The exact-key slope is -0.19 (SE 0.89) (line 66; RESULTS.md R4 row).

Two of the 11 ao contrasts also have CIs that exclude 0: search - shell_inspect +2.2 pp [+0.1, +4.6] (line 81) and run_python - shell_inspect -3.8 pp [-7.8, -0.7] (line 87). RESULTS.md itself says only "Most CIs include 0". The exact-key table also has small-n contrasts that are not null-looking, such as navigate - shell_inspect +4.5 pp [+0.0, +9.5] with 18 nodes (line 13). The basis for "only one exact-history decision" is that the first step is the only exact-history contrast with enough nodes (938).

So the heading presents ao an
  - Fix: At its one well-powered exact-history decision (the first step), the choice does not matter: think first vs look first, -0.1 pp [-0.9, +0.8] (938 nodes). Under the looser action+observation key (exploratory), all 11 contrasts with at least 30 nodes are within ±4 pp. Most CIs include 0, but two exclude it: search - shell_inspect +2.2 pp [+0.1, +4.6], and run_python - shell_inspect -3.8 pp [-7.8, -0.7]. Held-out slope: 0.07 (SE 0.30) with ao keys, -0.19 (SE 0.89) with exact keys.

- **UPHELD** (OVERSTATED, minor): "All 11 contrasts with at least 30 nodes are within ±4 pp."
  - Source: experiments/replication_openhands/results/summary.md line 76
  - Auditor: The 11-contrast list is headed 'Exploratory: all OpenHands top-2 class pairs with >= 30 nodes (ao)'. The pre-registered R2 covers only the 3 contrasts with >= 30 nodes in both agents, and only 1 of the 3 shares a sign. The section heading says 'pre-registered in PREREG.md', so the reader would take this as confirmatory.
  - Verifier: The numbers are right but the framing is not. experiments/replication_openhands/results/summary.md lines 76-87 list exactly 11 OpenHands top-2 class pairs with at least 30 nodes. All of them lie within ±4 pp; the largest is run_python - shell_inspect at -3.8 pp. That list is headed "Exploratory: all OpenHands top-2 class pairs with >= 30 nodes (ao)". So it is exploratory and uses action+observation (ao) history keys, where thoughts are ignored. It does not use exact history.

In the report, the sentence sits in a section marked "pre-registered in PREREG.md" and under the bullet "Where it does branch on an exact history, the choice does not matter." Under exact-history keys (summary.md lines 9-18) only one contrast has at least 30 nodes: think vs shell_inspect, with 938 nodes. So "11 contrasts" is false for exact-history nodes, and a reader would take the result as confirmatory.

PREREG.md R2 only asks for contrasts with at least 30 nodes in both agents. There are 3 of those (summary.md lines 70-74), and 1 of 3 share a sign.

The strongest support for the report is experiments/replication_openhands/RESULTS.md line 21: "All 11 OpenHands contrasts with at least 30 nodes are within ±4 pp." That does back the number and the ±4 pp bound. But RESULTS.md makes it a separate TL;DR item (item 3), not part of the exact-history item (item 2). It also does not call it pre-registered; its pre-registered table lists R2 as 1/3. No committed source supports the claim as it is placed in the re
  - Fix: All 11 contrasts with at least 30 nodes (exploratory, action+observation history keys rather than exact history) are within ±4 pp; the pre-registered R2 check found 1 of 3 shared contrasts agreeing in sign, all near-null.

- **UPHELD** (MISMATCH, minor): "Llama samples a 4-pp-worse first action 52% of the time"
  - Source: experiments/replication_openhands/results/summary.md lines 41-43, 88; RESULTS.md TL;DR item 3
  - Auditor: The 52% share and the -4.4 pp [-6.2, -2.8] effect come from all 394 Llama create_repro|search ao nodes, across all depths, not only the first action. The first-action-only effect is -6.6 pp (256 depth-0 nodes; PREREG.md line 12). No first-action-only share is reported.
  - Verifier: I could not find any committed source that supports "first action". The sources tie both the 52% and the ~4 pp to every create_repro|search decision node at every depth. The first action is only one subset of those nodes.
- experiments/replication_openhands/results/summary.md, line 41: the Llama ao decision nodes span depths 0 to 9.
- summary.md, line 43: create_repro - search [top2] is -4.4pp [-6.2, -2.8] over 394 nodes.
- summary.md, line 88: "Llama ao: at create_repro|search nodes, share of sibling runs choosing create_repro = 0.52". This share has no depth restriction.
- experiments/replication_openhands/RESULTS.md, lines 23-24 (TL;DR item 3): "-4.4 pp [-6.2, -2.8] (394 nodes). Llama still picks create_repro at 52% of those nodes."
- RESULTS.md, line 38: "52% of siblings, -4.4 pp". It also gives no depth restriction.
- experiments/replication_openhands/PREREG.md, line 12: the first-action-only effect is a different number, -6.6 pp [-9.2, -4.2], from 256 depth-0 nodes. It reports no share for those depth-0 nodes.
- Other hits for 52% are unrelated. The decisions/summary_*.md files report 52% uninformative nodes, and the immortal files are placebo tables.
REPORT.md line 411 contains the same sentence, so it supports nothing independently. The report's claim therefore combines an all-depth share and effect with a "first action" label. The error is minor, so I uphold the flag as minor.
  - Fix: At create_repro-vs-search decision nodes, Llama picks the 4.4-pp-worse action (create_repro) 52% of the time

- **Rejected** (OVERSTATED, minor): "0-1 nodes, against 394 for Llama"
  - Source: experiments/replication_openhands/results/summary.md lines 24, 43, 61; RESULTS.md TL;DR item 1
  - Auditor: OpenHands has 0 exact-history nodes and 1 action+observation node. Llama's 394 nodes use the action+observation key (thoughts ignored), not an identical history. The like-for-like comparison is 1 vs 394.
  - Verifier: Committed sources support the report's wording, so I am not upholding the flag.

- experiments/replication_openhands/RESULTS.md, lines 14-15 (TL;DR item 1), says the policy "almost never puts `create_repro` and `search` up as sibling choices after an identical history." It then gives: "Exact-history definition: 0 nodes. Action+observation definition: 1 node, against 394 for Llama." The report's "after an identical history: 0-1 nodes, against 394 for Llama" is a direct compression of those two lines. "0-1" is the range across the two definitions.
- The repo uses "identical history" as an umbrella term that covers both keys. RESULTS.md line 14 uses it that way. So does results/summary.md line 3, the header for every section including the ao ones: "sibling branches at nodes with identical history".
- results/summary.md backs the numbers:
  - The exact section (lines 7-18) has no create_repro-search pair, so 0 nodes.
  - OpenHands ao has create_repro - search [top2] with 1 node (line 24).
  - Llama ao has the same pair with 394 nodes (line 43).
- The like-for-like comparison the auditor wants, 1 vs 394, falls inside the stated "0-1" range. The claim that the agent almost never faces this choice holds under either definition, so nothing is inflated.
- At most, the report drops the label saying which definition gives 0 and which gives 1. That is a loss of detail that matches the source's own framing, not an overstatement.

- **UPHELD** (MISMATCH, minor): "**−0.1 pp [−0.9, +0.8]** (938 tasks)"
  - Source: experiments/replication_openhands/results/summary.md line 15
  - Auditor: think - shell_inspect [top2]: -0.1pp [-0.9, +0.8] (nodes 938, tasks 936). RESULTS.md loosely calls it '938 tasks'.
  - Verifier: The primary source, /home/user/judgement/experiments/replication_openhands/results/summary.md line 15 (exact-history section), reads: "think - shell_inspect [top2]: -0.1pp [-0.9, +0.8] (nodes 938, tasks 936)". Line 16 ([any]) gives the same counts. Line 10's "shell_inspect|think 938" is also a node count. The effect and CI in the report match, but 938 is the number of nodes, not tasks. The data gives 936 tasks.

The only committed text that supports "938 tasks" as written is /home/user/judgement/experiments/replication_openhands/RESULTS.md line 17 ("That is 938 tasks"), and REPORT.md lines 44 and 403 repeat it. RESULTS.md is a prose summary of summary.md, so it copied the node count and mislabelled it. It cannot outweigh the computed output. No other results file in experiments/replication_openhands/results/ gives a different count (summary.md is the only file there).

So the flag stands: the claim is a minor mislabel, nodes counted as tasks.
  - Fix: **−0.1 pp [−0.9, +0.8]** (938 nodes over 936 tasks)

- **Rejected** (OVERSTATED, minor): "Strong agents' reasoning text diverges at
  step 1, which leaves few exact-history nodes."
  - Source: experiments/replication_openhands/RESULTS.md Caveats; results/summary.md line 9
  - Auditor: The evidence comes from one strong agent (Qwen3-Coder with OpenHands): 935 of 961 exact-history nodes are at depth 0. RESULTS' caveats say 'One strong agent, one scaffold, Python repos only.'
  - Verifier: A committed source states the claim almost word for word. experiments/replication_openhands/RESULTS.md, "Interpretation (stated as a hypothesis, not a pre-registered finding)", lines 42-43: "Free experiments are only as rich as the agent's uncertainty. Strong agents branch rarely after identical histories, because their reasoning text diverges at the first step. So the yardstick covers few decisions..." The report's sentence copies this, including the generalization to "strong agents". It also sits under a heading the report labels "Reading (hypothesis)", which matches how RESULTS.md frames it.

The data in the flag is correct. experiments/replication_openhands/results/summary.md line 9 shows 961 decision nodes, 935 of them at depth 0, and the Caveats section says "One strong agent, one scaffold, Python repos only." That makes the generalization speculative, but the report already presents it as speculation. So the report is not overstating its committed source: it restates the source's own hypothesis faithfully and labels it the same way. Adding "for Qwen3-Coder" would be a nice tightening, but the sentence as written is supported.

## 6. Rubric mining did not confabulate (Exp 2)

- **UPHELD** (OVERSTATED, major): "pairwise contrastive mining with aligned steps is robust to this failure. That is good news for preference-mining pipelines."
  - Source: experiments/hindsight/results/summary_exp2.md lines 1-7 (judge = opus, 60 items); research/notes/redteam_interpretation.md lines 367-368
  - Auditor: One judge (Opus), 60 same-task twin pairs from one dataset. 0/180 phantom citations, but 11.7% of differences (21/180) cite at least one shared-prefix step. The red-team note states: 'Exp 2 does not test the realistic rubric-mining risk: contrasts across *different* tasks, where confounding, not confabulation, is the problem.' The design also did no step alignment: the prompt just shows Run A and Run B with numbered steps, and step numbers match only because the prefixes are byte-identical (build_items.py lines 166-172).
  - Verifier: No committed source supports the claim as written. The only other place it appears is /home/user/judgement/REPORT.md lines 439-440, which is the same report text, so it is not independent support.

What the sources say:
- /home/user/judgement/experiments/hindsight/results/summary_exp2.md lines 1-9: one judge (Opus) and 60 items, giving 180 differences. The phantom rate is 0.000, but 11.7% of all differences, and 18.3% of the #1 differences, fall partly inside the shared prefix.
- /home/user/judgement/research/notes/redteam_interpretation.md lines 356-368: calls this a clean null for the pre-registered confabulation metric. It also says outright that "Exp 2 does not test the realistic rubric-mining risk: contrasts across *different* tasks, where confounding, not confabulation, is the problem."
- /home/user/judgement/research/notes/novelty_hindsight_exchange_rates.md line 21: "The in-repo data do not yet support the premise."
- The same file, lines 309-314: proposes further tests (renumbered or unaligned step indices, other miner families, same-outcome twins) "since aligned indices may explain Opus's 0%". It says that if phantom rates stay near zero, C3 should be reported "as a negative result, not a claim". So the authors treat robustness as untested beyond this one setting.
- /home/user/judgement/experiments/hindsight/build_items.py lines 159-172: the prompt just shows Run A and Run B with their steps rendered. Nothing aligns the steps. The step numbers coincide only because 
  - Fix: with an Opus miner on 60 same-task twin pairs (whose step numbers coincide over the byte-identical shared prefix), side-by-side contrastive mining produced no differences that cited only shared-prefix steps (0/180), though 11.7% of differences cited at least one prefix step. This is a null for confabulation in this setting only. It does not test cross-task contrasts, where confounding rather than confabulation is the main risk for preference-mining pipelines.

- **UPHELD** (OVERSTATED, minor): "## 6. Rubric mining did not confabulate (Exp 2, negative result)"
  - Source: experiments/hindsight/analyze_exp2.py lines 18-23; results/summary_exp2.md line 7
  - Auditor: The pre-registered metric only counts a difference as confabulated when all of its cited steps fall inside the shared prefix. 11.7% of differences partly cite prefix steps, and the analysis never checks whether the described differences are true. The result is a null on this one phantom-citation metric, not evidence that no confabulation happened.
  - Verifier: I could not find a committed source that supports the heading as written.

- **PREREG.md (lines 77-83), the strongest candidate.** It defines the primary metric as the phantom citation rate. A difference "whose cited steps all lie inside the byte-identical Phase 1" is "a confabulated difference by construction." That condition is enough to count as confabulation, but it is not required for it. Nothing in PREREG says a difference that cites a post-divergence step is therefore true.
- **analyze_exp2.py (lines 18-23).** It sorts differences by citation location only: no_citation, phantom_all_in_shared_prefix, partly_in_shared_prefix and post_divergence. It never checks whether the described differences are accurate.
- **experiments/hindsight/results/summary_exp2.md (lines 5-8).** The phantom rate is 0.000 and the class split is post_divergence 0.883 and partly_in_shared_prefix 0.117. Among the top-ranked differences, 18.3% partly cite prefix steps. The flag gives the path as results/summary_exp2.md, but the file is under experiments/hindsight/. The numbers are as the flag states.
- **research/notes/redteam_interpretation.md (lines 356-368).** It calls the result "a clean null for the hypothesis" on "the pre-registered confabulation metric." It also says Exp 2 does not test the realistic rubric-mining risk. That supports a null on one metric, not a claim that no confabulation happened.
- **REPORT.md line 61.** The committed report's own summary words it accurately: "did **not** c
  - Fix: ## 6. Rubric mining did not confabulate differences inside the shared prefix (Exp 2, null on the pre-registered phantom-citation metric)

## 8. Toolkit

- **UPHELD** (OVERSTATED, major): "node effects recover a planted −0.15 effect under task-difficulty confounding"
  - Source: hindsight_audit/tests/test_audit.py, make_runs() and test_node_effects_recover_planted_effect
  - Auditor: In make_runs, task difficulty (base ~ U(0.1, 0.8)) varies by task, but the first action is chosen with probability 0.5 regardless of difficulty: first = "A" if rng.random() < 0.5 else "B". The docstring mentions a 'second, confounded behavior C', but no C is generated. Difficulty is therefore heterogeneous but not a confounder, because it does not affect which action is chosen. The test checks |effect − (−0.15)| < 0.04 and held-out calibration slope in (0.6, 1.4). Both pass when run.
  - Verifier: The flag is correct. hindsight_audit/tests/test_audit.py is the only test file in hindsight_audit/tests/, and it is clean in the working tree. In make_runs(), each task draws a difficulty with base = rng.uniform(0.1, 0.8). The first action is then chosen independently of that difficulty: first = "A" if rng.random() < 0.5 else "B". The docstring says "Easy tasks also make 'A' more likely ... (we model that by also adding a second, confounded behavior 'C' later)", but the code never generates a 'C' and never makes action choice depend on base. Difficulty therefore varies across tasks without confounding the A/B choice; within each node the action is randomized. The test checks only that |effect - (-0.15)| < 0.04 and that the held-out calibration slope is in (0.6, 1.4). The phrase "under task-difficulty confounding" appears only in the module docstring and in the report. No committed simulation test makes difficulty drive action choice: the class-branch test _class_logs also uses p=0.5 regardless of difficulty. The repo does model task-difficulty confounding elsewhere, in experiments/pilot/confounding_pilot.py and PILOT_FINDINGS.md, but those files are not the hindsight_audit tests the report sentence describes. Nothing committed supports the claim as written.
  - Fix: node effects recover a planted −0.15 effect (within ±0.04) when task difficulty varies across tasks and the action is randomized at each node (difficulty does not drive the action choice in this test)

- **UPHELD** (OVERSTATED, minor): "`hindsight_audit/demo_nebius.py` runs the instruments end to end on the public data."
  - Source: hindsight_audit/demo_nebius.py lines 1-5, 10-11, 27-60; hindsight_audit/DEMO_OUTPUT.txt
  - Auditor: The demo runs only find_twins, branch_nodes, node_effects, heldout_calibration and joint_effects, plus a naive dashboard comparison. It does not call the leakage audits (twin_gap, outcome_swap_effect, phantom_auc), asof_view, class_branch_nodes or contrast_effect. It reads a derived file (/home/user/data/derived/nebius_cmdseq.parquet) built from the public Nebius SWE-agent trajectories (80,036 runs).
  - Verifier: The flag is correct. I found no committed source that supports the claim as written.

- **What the script runs:** /home/user/judgement/hindsight_audit/demo_nebius.py imports only Step, Trajectory, find_twins, branch_nodes, node_effects, heldout_calibration and joint_effects. Its main() calls find_twins, branch_nodes, node_effects and heldout_calibration, then a naive dashboard-slope comparison. joint_effects is not called directly; it runs only inside heldout_calibration (/home/user/judgement/hindsight_audit/natural_experiments.py line 60).
- **What it leaves out:** The script never calls twin_gap, outcome_swap_effect, phantom_auc, asof_view, class_branch_nodes or contrast_effect. Section 8 lists all of these as the toolkit's instruments, so "runs the instruments end to end" reads as covering them all.
- **What it does prove:** /home/user/judgement/hindsight_audit/DEMO_OUTPUT.txt shows a complete run on 80,036 trajectories: twin pairs, branch nodes, node fixed-effect estimates and the held-out calibration slope (0.92), plus the naive comparison. That supports the narrower wording below.
- **Its own description:** The script's docstring describes exactly those three steps on the public Nebius SWE-agent trajectories. It reads a derived parquet file at /home/user/data/derived/nebius_cmdseq.parquet.
- **Other mentions:** The only other place the phrase appears is the same sentence in REPORT.md line 485. README line 63's "end to end" refers to the immortal and provable_nulls pipel
  - Fix: `hindsight_audit/demo_nebius.py` runs twin finding, branch-node effects and held-out calibration end to end on the public Nebius SWE-agent trajectories (80,036 runs); output is in `hindsight_audit/DEMO_OUTPUT.txt`.

- **UPHELD** (MISMATCH, minor): "`hindsight_audit/` (pure Python, numpy and pandas)"
  - Source: hindsight_audit/audit.py line 3 and line 12
  - Auditor: audit.py imports scipy (`from scipy import stats`) and calls stats.wilcoxon in paired_effect. paired_effect is used by twin_gap and outcome_swap_effect.
  - Verifier: The flag is correct. In /home/user/judgement/hindsight_audit/audit.py, line 3 is a top-level `from scipy import stats`. Line 12 calls `stats.wilcoxon` inside `paired_effect`, and both `twin_gap` and `outcome_swap_effect` use `paired_effect`. Because /home/user/judgement/hindsight_audit/__init__.py imports from `.audit`, the package cannot even be imported without scipy. So scipy is a hard dependency.

`phantom_auc` (audit.py line 28) also imports `sklearn.metrics.roc_auc_score` inside the function, so scikit-learn is needed for that one function as well.

The best source I found for the report's wording is README.md line 33, which describes the toolkit as "(numpy and pandas, with simulation tests)". That line repeats the same omission, though, and the committed code contradicts it, so it doesn't make the claim correct. README.md line 55 lists the environment as "numpy, pandas, pyarrow and scikit-learn", which also leaves out scipy. No committed source shows the toolkit running on numpy and pandas alone. Calling it "pure Python" is fine, since there are no compiled extensions of its own.
  - Fix: `hindsight_audit/` (pure Python; numpy, pandas and scipy, plus scikit-learn for `phantom_auc`)
