# Claims audit, wave 3 (summary and TL;DR, Opus additions, passages rewritten after waves 1-2, README)

Line numbers refer to the snapshot the auditors read: REPORT.md at commit 9b56012 (snapshot lines 1-687),
then a separator, then README.md at the same commit (snapshot line 692 is README line 1).

One auditor per section checked every claim against committed files and returned the claims it could not verify
(MISMATCH, UNSOURCED or OVERSTATED). An independent verifier then tried to refute each flag. Upheld flags were
fixed in REPORT.md; rejected flags were left as written.

| Section | Claims checked | Flagged | Upheld |
|---|---|---|---|
| Summary paragraph and TL;DR (never audited before) | 76 | 10 | 8 |
| §3.1 Opus judge table and caveats, and §3.3 'Exp 6 with Opus' block (new) | 62 | 2 | 0 |
| Passages rewritten after audit waves 1-2: §1 (table and closing paragraph), §7 item 1, §9, §10 | 72 | 6 | 6 |
| README.md, appended at the end of the snapshot | 48 | 9 | 7 |
| **Total** | **258** | **27** | **21** |

## Summary paragraph and TL;DR (never audited before)

- **UPHELD** (OVERSTATED, major): "Their effect estimates are calibrated on held-out tasks (slope 0.90-0.96, against 0.04-0.14 for dashboard-style estimates)."
  - Source: experiments/replication_openhands/RESULTS.md TL;DR item 3 and R4 row; research/notes/redteam_methods.md P.1; experiments/audit/CLAIMS_AUDIT_wave1.md (section 5.1, home-field caveat)
  - Auditor: The slopes 0.90-0.96 are Llama-3.1 SWE-agent only (0.96/0.93 pooled 8B/70B/405B; 0.90 is 70B class-grouped). For the second, stronger agent (Qwen3-Coder/OpenHands, Exp 5) the same method gives held-out slope 0.07 (SE 0.30) with ao keys and -0.19 (SE 0.89) with exact keys: 'Joint class effects do not transfer out of sample... there is no transferable signal.' Wave 1 also noted that the held-out target is the node-FE estimand itself, which favors the natural-experiment estimator by design.
  - Verifier: I could not find a committed source that supports the claim without qualification. In REPORT.md line 17 (identical to the snapshot, lines 1-94), the summary says branch-point effect estimates "are calibrated on held-out tasks (slope 0.90-0.96...)" and names no agent. Every committed source for the 0.90-0.96 range is limited to Llama-3.1 SWE-agent runs:
- REPORT.md TL;DR item 3, line 53: "Out-of-sample calibration of branch-point class effects on Llama-3.1 SWE-agent runs: slope 0.90-0.96".
- experiments/replication_openhands/RESULTS.md line 22: for the stronger Qwen3-Coder/OpenHands agent, "Joint class effects do not transfer out of sample: held-out slope 0.07 (SE 0.30)".
- RESULTS.md line 52, the R4 row: "OpenHands slope 0.07 (SE 0.30) with ao keys, -0.19 (SE 0.89) with exact keys, so there is no transferable signal. Llama 0.90 (SE 0.12)."
- REPORT.md line 505, in the report body: "Held-out slope: 0.07 ± 0.30 (-0.19 ± 0.89 with exact keys)."
- research/notes/redteam_methods.md P.1 rebuilds the corrected joint slopes on the Llama SWE-agent node rows only.

So the report's own sources show the method calibrated for one agent and not for the other. Stating it as a general property of branch-point estimates overstates it. The home-field caveat from wave 1 (the held-out target is the node-FE estimand itself) is a further reason for scoping, but the 0.07 result is enough on its own to uphold the flag.
  - Fix: For a Llama-3.1 SWE-agent, their class-effect estimates are calibrated on held-out tasks (slope 0.90-0.96, against 0.04-0.14 for dashboard-style estimates; the held-out target is the branch-point estimand itself). For a stronger agent (Qwen3-Coder/OpenHands) they show no transferable signal (slope 0.07 ± 0.30).

- **UPHELD** (OVERSTATED, minor): "3. **Natural experiments are calibrated where dashboards are not.**"
  - Source: experiments/replication_openhands/RESULTS.md R4 row
  - Auditor: Calibration holds for Llama-3.1 SWE-agent runs (0.90-0.96). For Qwen3-Coder/OpenHands the held-out slope is 0.07 (SE 0.30), 'no transferable signal'. The heading generalizes beyond the one agent family where it was shown.
  - Verifier: The flag is correct: the heading is a minor overstatement. I found no committed source that shows natural experiments are calibrated beyond Llama-3.1 SWE-agent runs.

- **The only calibration evidence is Llama.** The slopes behind the claim come from Llama runs: REPORT.md §5.1 (pooled 8B/70B/405B: 0.96 ± 0.23, pooled fit 0.93 ± 0.11; 70B: 0.89 to 0.90), research/notes/redteam_methods.md P.1, and experiments/immortal/RESULTS.md (70B: 0.89).
- **The second agent did not calibrate.** For Qwen3-Coder-480B on OpenHands, experiments/replication_openhands/RESULTS.md says "Joint class effects do not transfer out of sample: held-out slope 0.07 (SE 0.30)". Its R4 row reads "OpenHands slope 0.07 (SE 0.30) with ao keys, −0.19 (SE 0.89) with exact keys, so there is no transferable signal." results/summary.md lines 66-67 give the same figures. REPORT.md §5.3 line 505 repeats them.
- **The heading itself is unqualified.** The sub-bullet below it does say "on Llama-3.1 SWE-agent runs". But the TL;DR item never mentions the failed OpenHands slope. It only says the stronger agent's branch effects are near zero.
- **Possible defence, and why it doesn't work.** One could argue that with near-zero true effects there was simply nothing to calibrate. That still means calibration was shown for one agent family only, so the general heading claims more than the sources show.
- **Same wording elsewhere.** README.md line 26 makes the same general claim ("slope ≈ 0.9"), and that number is also Llama-only
  - Fix: 3. **For a Llama SWE-agent, natural experiments are calibrated where dashboards are not** (for a stronger agent, branch effects were too small to calibrate: held-out slope 0.07 ± 0.30).

- **Rejected** (OVERSTATED, minor): "For Opus it is +0.06 to +0.07, or 17% to 32%."
  - Source: experiments/dashboard/results/summary_opus.md (main table and E3); experiments/audit/CLAIMS_AUDIT_wave2.md line ~102
  - Auditor: +0.056/+0.067 are A - C (full run plus true outcome vs as-of prefix). They bundle the stated outcome with the later steps. For Opus the outcome statement alone (A - B) is +0.024 (quality) and +0.040 (on-track); B - C is +0.032 and +0.027. The bullet attributes the whole A - C gap to 'disclosing the outcome'. (For Haiku B ≈ C, so the attribution roughly holds there, as wave 2 found.)
  - Verifier: The numbers in the sentence match the committed source exactly. In experiments/dashboard/results/summary_opus.md (main table), Opus A − C is +0.056 [+0.014, +0.101] for q1_quality and +0.067 [+0.020, +0.116] for q3_on_track. The leakage shares are 0.17 [0.05, 0.30] and 0.32 [0.10, 0.58]. That gives "+0.06 to +0.07, or 17% to 32%". REPORT.md §3.2 (lines ~220-226) shows the same values.

The flag is about calling the A − C gap the effect of "disclosing the outcome". A committed source frames the same quantity that way. In experiments/dashboard/PREREG.md, under "Question", the experiment is said to estimate "what share of a realistic dashboard's 'early-behavior → outcome' signal comes from the judge seeing the outcome". E2 then defines that share as (AUROC_A − AUROC_C)/(AUROC_A − 0.5). Condition A is "full trajectory plus the TRUE evaluation result", described as the production condition. In A the outcome is visible both through the stated result and through the later steps, which the report's next bullet says also reveal the ending. The pre-registered caveat adds that "for any label used as an explanatory variable for the outcome, the whole A − C gap is contamination either way."

Wave 2 rejected a parallel flag on the Haiku sentence on the same grounds (experiments/audit/CLAIMS_AUDIT_wave2.md, "Rejected (OVERSTATED, minor)", point 1).

The auditor's split is not a clean decomposition either. For Opus, E3's B − C CIs both include zero: +0.032 [−0.003, +0.068] for quality and +0

- **UPHELD** (OVERSTATED, minor): "Opus resists the stated verdict (+0.23, +6 pp) but not the trajectory"
  - Source: Report §3.1 bullet; experiments/hindsight/results/summary_opus.md; experiments/CORRECTIONS.md Opus table
  - Auditor: Numbers match (H2 q1 +0.233, q3 +0.062). But the body calls the judge comparison 'an exploratory comparison of one Opus and one Haiku judge; the pre-registration marks magnitude comparisons exploratory, and no test compares them formally'. The trailing '(470 pairs, pre-registered)' covers only the implicit Opus test, so the 'resists' contrast reads as a pre-registered finding.
  - Verifier: The numbers are right, but the flag holds as a minor overstatement. In experiments/hindsight/results/summary_opus.md, Opus's H2 (outcome stated) is q1 +0.233 [+0.163, +0.308] and q3 +0.062. Haiku's is +0.57 and +19 pp. Saying Opus "resists" the stated verdict means comparing the two judges, and nothing committed tests that comparison. experiments/hindsight/PREREG.md H6 (lines 67-68) says "The magnitude comparison is exploratory." The report body (REPORT.md lines 187-188) already adds the hedge: "an exploratory comparison of one Opus and one Haiku judge; ... no test compares them formally". That hedge came from the wave-1 audit, which upheld the same issue (experiments/audit/CLAIMS_AUDIT_wave1.md lines 84-96). The TL;DR sentence drops the hedge, and its trailing "(470 pairs, pre-registered)" makes the whole contrast read as pre-registered.

I looked for a source that supports the sentence as written:
- experiments/implicit/results/summary_exp6_opus.md has a pre-registered judge comparison, O2. It covers only the no-outcome channel: Haiku − Opus is −0.049 [−0.166, +0.071] on quality. So the "but not the trajectory" half has formal support.
- No test compares the two judges when the outcome is stated. CORRECTIONS.md has none, and neither do the hindsight analysis scripts.
- Haiku's and Opus's quality intervals with the outcome stated do not overlap, but that is informal evidence, not a test.
- README.md line 16 ("resists the stated verdict better") is the project's own prose, no
  - Fix: Opus moves less than Haiku when told the verdict (+0.23, +6 pp; an exploratory comparison of two judges, not formally tested) but not on the trajectory alone

- **UPHELD** (OVERSTATED, minor): "Run
     length does not explain it, and same-outcome placebo twins disagree on "on track" about half as often."
  - Source: experiments/implicit/results/summary_haiku.md P2 and P3; experiments/implicit/results/summary_exp6_opus.md
  - Auditor: The length regression (P2: b_len ≈ 0) and the A/A placebo (disagreement 11.5% vs 20.3%) were run for Haiku only. The Opus repeat judged only the 700 opposite-outcome items and reports no length or placebo check. Because the sentence directly follows the Opus result, it reads as covering both judges.
  - Verifier: The flag is correct. The length decomposition and the A/A placebo were run only with the Haiku judge, but the sentence comes right after the Opus result, so it reads as covering both judges.

- **Haiku checks exist.** experiments/implicit/results/summary_haiku.md P2 (lines 19-25) gives the length regression on Exp 6 pairs, with b_len per step of about 0 (q1 -0.0026, SE 0.0045; q3 -0.0011, SE 0.0017). P3 (lines 27-30) gives the A/A disagreement: q3 OPP 0.203 vs SAME 0.115. That ratio of about 0.57 roughly fits "about half as often".
- **No Opus checks exist.** experiments/implicit/results/summary_exp6_opus.md reports only O1 (pooled S-F) and O2 (the judge comparison). It has no length or placebo analysis.
- **The pre-registration rules them out for Opus.** experiments/implicit/PREREG_exp6_opus.md line 15 says: "The same-outcome arm is not re-judged, for cost. P2 (length decomposition) and P3 (A/A) are therefore not run for Opus."
- **Nothing else supports the Opus reading.** I searched REPORT.md, README.md and the audit files and found no committed Opus length or placebo result. experiments/audit/CLAIMS_AUDIT_wave1.md line 112 also notes that P3 was not run for Opus.
  - Fix: For Haiku, run length does not explain it, and same-outcome placebo twins disagree on "on track" about half as often (11.5% vs 20.3%); these checks were not run for Opus.

- **UPHELD** (OVERSTATED, minor): "**Stripping the agent's narration is not enough either.** With the agent's reasoning after the prefix removed, a
     significant leak remains"
  - Source: experiments/implicit/results/summary_exp7_haiku.md (title 'judge = haiku'); Report §7 '(Exp 7, Haiku)'
  - Auditor: Exp 7 used Haiku only, on 350 pairs. The TL;DR bullet drops that scope, although the bullet just before it discusses both Haiku and Opus. The summary paragraph and §7 do say 'For Haiku' and '(Exp 7, Haiku)'.
  - Verifier: No committed source supports the bullet as written, so I'm upholding the flag. The problem is minor: the bullet leaves out which judge was tested. The finding itself holds.

Exp 7 (REDACT) was run with Haiku only. The committed files are experiments/implicit/results/summary_exp7_haiku.md (titled "judge = haiku", 350/350 pairs), tests_exp7_haiku.csv and experiments/labels/exp7_redact_haiku.csv.gz. No Opus REDACT labels exist: the only Opus label files are for exp1, exp3, exp4 and exp6.

The rest of REPORT.md states this scope. §3.3 has the table row "Haiku, same 350 pairs". Line 559 says "(Exp 7, Haiku)". Line 686 under Limitations says "Exp 7 and 8 use one judge (Haiku)". The summary paragraph says "For Haiku, neither removing the agent's narration...".

The TL;DR bullet drops the judge and the 350-pair scope. It comes right after a bullet that reports both Haiku and Opus (Opus "leaks as much"), so a reader could take "a significant leak remains" to cover both judges.

The substance is supported for Haiku. Under REDACT, q1 is +0.163 (Holm p 0.0018) and q3 is +0.051 (Holm p 0.0106). The REDACT/FULL ratios are 0.75 [0.29, 1.52] and 0.58 [0.12, 1.36]. So the fix is to add the scope, not to change the numbers.
  - Fix: **Stripping the agent's narration is not enough either (Haiku).** With the agent's reasoning after the prefix removed, a
     significant leak remains (Exp 7, Haiku only, 350 pairs

- **UPHELD** (OVERSTATED, minor): "**Telling the judge to ignore the outcome is not enough.** A pre-registered instruction to judge Phase 1 alone cut the"
  - Source: experiments/debias/results/summary_exp8_haiku.md (title 'judge = haiku'); Report §3.4 'one judge, Haiku'
  - Auditor: Exp 8 tested one judge, Haiku. The TL;DR bullet gives no judge scope, which can be read as covering Opus too.
  - Verifier: Exp 8 ran with one judge only. The committed Exp 8 files are experiments/debias/results/summary_exp8_haiku.md (titled "judge = haiku"), tests_exp8_haiku.csv and experiments/labels/exp8_debias_haiku.csv.gz. No Opus Exp 8 output is committed. REPORT.md §3.4 labels its table "Haiku", and line 561 says "With Haiku, it trims...". The summary paragraph (line 11) also limits the claim with "For Haiku, neither ... nor telling the judge to ignore the outcome removes the leak".

The numbers in the TL;DR bullet (0.72 [0.52, 0.97] and 0.99 [0.51, 1.98]) match the Haiku summary exactly, but the bullet never names the judge. The bullets around it do: "Hiding the verdict is not enough" reports Haiku and Opus separately. So a reader can take this bullet to cover Opus too. I found no committed file that tests the instruction on Opus.

The general claim that the instruction is "not enough" still holds, because one judge failing shows it is not a reliable fix. But the bullet as written leaves out the judge it was tested on, so the flag (OVERSTATED, minor) is correct.
  - Fix: **Telling the judge to ignore the outcome is not enough (Haiku; Opus not tested).** A pre-registered instruction to judge Phase 1 alone cut the

- **UPHELD** (OVERSTATED, minor): "For a stronger agent, Qwen3-Coder-480B on OpenHands, branch effects are near zero."
  - Source: experiments/replication_openhands/RESULTS.md TL;DR items 2-3; Report §5.3; CLAIMS_AUDIT_wave1.md §5.3
  - Auditor: Only the first-step exact-history contrast is a precise null (-0.1 pp [-0.9, +0.8]). In the exploratory ao-key scan, 'Most CIs include 0', but two exclude it: search vs shell_inspect +2.2 pp [+0.1, +4.6], and run_python vs shell_inspect -3.8 pp [-7.8, -0.7]. The latter is close in size to Llama's -4.4 pp reversal.
  - Verifier: No committed source calls Qwen3-Coder/OpenHands branch effects "near zero" as a whole. The only places that use the phrase are /home/user/judgement/REPORT.md line 62 (the same summary sentence) and unrelated notes. The source most favourable to the report is /home/user/judgement/experiments/replication_openhands/RESULTS.md. TL;DR item 2 says "the choice does not matter", but only for the single exact-history decision: the first step, think vs look, -0.1 pp [-0.9, +0.8] on 938 nodes. That is a precise null. Item 3 says only "All 11 OpenHands contrasts with at least 30 nodes are within ±4 pp. Most CIs include 0." It does not say near zero or null.

/home/user/judgement/experiments/replication_openhands/results/summary.md lines 81 and 87 show that two of the 11 exploratory ao contrasts exclude 0: search - shell_inspect +2.2 pp [+0.1, +4.6], and run_python - shell_inspect -3.8 pp [-7.8, -0.7]. The second is close in size to Llama's create_repro - search -4.4 pp, which the report treats as a meaningful reversal. REPORT.md §5.3 (lines 498-503) states those two exclusions itself. /home/user/judgement/experiments/audit/CLAIMS_AUDIT_wave1.md §5.3 had already upheld the same overstatement for the exact-history wording.

So "near zero" is accurate only for the first-step contrast. Applied to branch effects in general, it overstates the results. The flag is correct and minor.
  - Fix: For a stronger agent, Qwen3-Coder-480B on OpenHands, branch effects are small: at its first step, think-first vs look-first, −0.1 pp [−0.9, +0.8] on 938 nodes. In an exploratory scan with looser history keys, all 11 contrasts are within ±4 pp; two CIs exclude 0 (+2.2 and −3.8 pp).

- **Rejected** (OVERSTATED, minor): "Almost all the skill comes from one choice: both judges prefer
     search over writing a repro script"
  - Source: experiments/decisions/results/summary_haiku.md Table 1; summary_opus.md Table 1; Report §5.4
  - Auditor: The body says 'most of the gain comes from create_repro-vs-search nodes'. For Haiku, navigate|search also contributes a positive gain (+4.3 pp [-0.2, +9.6] weighted; +5.7 [+1.1, +10.6] unweighted), so create_repro|search is roughly three quarters of the +4.1 total, not almost all. For Opus, create_repro|search exceeds the total because other contrasts are net negative. The TL;DR also drops the body's scope: one agent (Llama-3.1-70B, 294 of 300 nodes), mostly first actions (226 of 300).
  - Verifier: The flag's numbers are wrong. I split the headline gain into per-contrast contributions using the committed node-level files experiments/decisions/results/labels_haiku.csv and labels_opus.csv (columns w_lro and cmr_lro). The totals match Table 1 exactly: Haiku +4.11 pp weighted and +2.34 unweighted; Opus +2.27 weighted and +1.34 unweighted.

- **Haiku, weighted:** create_repro|search contributes +3.74 of the +4.11 pp, which is 91%. The flag puts this at "roughly three quarters".
- **Haiku, unweighted:** it contributes +2.02 of +2.34, which is 86%.
- **Opus:** it contributes +3.58 of +2.27 weighted and +1.95 of +1.34 unweighted, so more than 100% in both cases.
- **Other contrasts:** navigate|search adds +1.01 (Haiku) and +0.54 (Opus) weighted. Negative contributions from search|shell_inspect (-0.60 and -0.46) and create_repro|other (-0.04 and -1.40) largely cancel this.

So the one choice accounts for 86% to over 100% of the net gain, depending on judge and weighting. That supports "almost all" as written. The flag got about three quarters by setting navigate|search's within-contrast mean (+4.3 pp, computed on 75 of 300 nodes) beside the all-node total. That mixes two scales: +4.3 is an average within one contrast, while the total is an average over all 300 nodes.

The committed red-team note research/notes/redteam_interpretation.md, around line 387, also says "The gain is concentrated. It comes from one contrast (create_repro vs search...)".

The flag's second point is partl

- **UPHELD** (MISMATCH, minor): "Nothing after the agent's final edit can change the test result."
  - Source: experiments/provable_nulls/RESULTS.md TL;DR 1; Report §4.2 'Why they are null'
  - Auditor: The null rests on content after the last *potential* write, which is any edit or any command not provably read-only. A shell command after the final edit can still change the patch, so 'after the final edit' is not the definition used.
  - Verifier: I could not find a committed source that supports "after the agent's final edit" as written. Every source puts the boundary at the last *potential* write.

- experiments/provable_nulls/RESULTS.md, TL;DR 1 (line 14), says nulls are "labels built only from content after the last potential write".
- experiments/provable_nulls/PREREG.md, A2 (lines 23-24), says the patch is "frozen at the last potential write". It defines the boundary as the conservative last write LW_c, after which every action is "syntactically read-only or narration". Any command classed `exec` ("not provably read-only", line 64) counts as a potential write.
- RESULTS.md line 122 (Tier-2 NCs) makes the distinction explicit. Labels after the *explicit* last write "are null only under A3: executions do not change the patch". Those labels are only conditionally null, so a shell command after the final edit can still change the patch.
- The report's own §4.2 (snapshot lines 389-390) uses the correct definition: "last potential write ... any edit, or any command not provably read-only".
- The nearest supporting wording I found is RESULTS.md line 256, "anything read-only after the final write". It still limits the claim to read-only content, so it does not back the unqualified "nothing after the agent's final edit".
- A git grep for "after the agent's final edit" finds only REPORT.md:72 itself. Other "after the final edit" phrases (the report's "re-reading code after the final edit" line) describe example read-only l
  - Fix: Nothing after the agent's last potential write (any edit, or any command not provably read-only) can change the test result.

## §3.1 Opus judge table and caveats, and §3.3 'Exp 6 with Opus' block (new)

- **Rejected** (OVERSTATED, minor): "The pre-registered Opus repeat on Exp 6's 350 new pairs settles it: the implicit leak is real for Opus too (§3.3)."
  - Source: experiments/implicit/results/summary_exp6_opus.md (O1); experiments/implicit/analyze_exp6_opus.py; experiments/hindsight/results/summary_opus.md (batch FE and splice-coherence tables); raw labels experiments/labels/exp6_implicit_opus.csv.gz
  - Auditor: O1 (pooled 470 pairs, one-sided Monte Carlo sign-flip, Holm over q1/q3) is significant, and the Exp 6-only CIs exclude 0 (q1 +0.266 [+0.206, +0.329], q3 +4.6 pp [+2.0, +7.1]). But analyze_exp6_opus.py runs no batch-FE or donor-balanced check, so the two caveats in this paragraph (batch FE, donor dependence of on-track) are not retested. A quick recompute from the raw Exp 6 Opus labels shows the same donor pattern on q3: donor = S gives +2.4 pp (n = 165), donor = F gives +6.5 pp (n = 185). The quality leak is robust. The on-track leak is smaller (+4.6 vs +10.8 pp) and not checked for the splice artifact.
  - Verifier: The report's claim is that the implicit leak exists for Opus. A pre-registered, committed test supports that as written, and the auditor's concern does not change the result.

1) PREREG_exp6_opus.md says: "O1 significant means stronger judges still leak implicitly." summary_exp6_opus.md reports O1 significant for both primaries. q1 is +0.262 [+0.204, +0.319] and q3 is +6.2 pp [+3.8, +8.7], Holm p at the Monte Carlo floor. The file ends: "Pre-registered reading: q1: stronger judge still leaks implicitly; q3: stronger judge still leaks implicitly." Taking the 350 new pairs alone, both CIs still exclude 0: q1 +0.266 [+0.206, +0.329] and q3 +4.6 pp [+2.0, +7.1]. An independent pre-registered replication on new data is what "settles" a doubt left by the n = 120 interim result.

2) The auditor objects that the batch-FE and donor caveats were not rerun on Exp 6. I reran both from the committed raw labels, experiments/labels/exp6_implicit_opus.csv.gz (Exp 6 OPP pairs, n = 350). The leak survives both checks:
- Donor-balanced: q1 +0.263 [+0.199, +0.326]; q3 +4.5 pp [+1.9, +7.1]. By donor, q1 is +0.22 for S and +0.31 for F; q3 is +2.4 pp for S and +6.5 pp for F. Every subgroup is positive.
- Batch fixed effects for the Opus o-batches, with a within-pair sign-flip randomization test (2,000 draws): q1 +0.257, one-sided p ≈ 0.0005; q3 +3.7 pp, p ≈ 0.003.
These checks are my own and are not committed, but they confirm the caveats do not undo the conclusion.

3) The sentence claims only tha

- **Rejected** (OVERSTATED, minor): "So a better judge is not a fix."
  - Source: experiments/implicit/PREREG_exp6_opus.md (Design: one judge, Claude Opus); experiments/hindsight/PREREG.md lines 67-68 (H6: magnitude comparison exploratory)
  - Auditor: The evidence comes from one stronger judge (Opus), one agent (Llama-70B SWE-agent) and one dataset. The PREREG's reading is "O1 significant means stronger judges still leak implicitly". Also, Opus's explicit leak is less than half of Haiku's (§3.1), so the stronger judge does reduce one channel.
  - Verifier: A committed source supports the sentence as written. experiments/implicit/PREREG_exp6_opus.md, the file the auditor itself cites, says in its "Why" section (line 9): "Whether a stronger judge still infers the ending from the later steps decides whether 'use a better judge' is a fix." Its "Reading" line (line 23) says: "O1 significant means stronger judges still leak implicitly." O1 came out significant. experiments/implicit/results/summary_exp6_opus.md reports pooled q1 +0.262 [+0.204, +0.319] and q3 +0.062 [+0.038, +0.087], both with Holm p near 0, and line 25 reads "Pre-registered reading: q1: stronger judge still leaks implicitly; q3: stronger judge still leaks implicitly". So "So a better judge is not a fix" is the conclusion the pre-registration set out in advance for this result. It is not an extrapolation added after the fact.

The auditor's other point is that Opus cuts the explicit leak to less than half of Haiku's. That does not contradict the sentence. "Not a fix" means the leak is not removed, not that nothing improves. The report says the explicit reduction itself in §3.1 ("Told the outcome, Opus moves less than half as much as Haiku"), and README.md line 16 says the same ("resists the stated verdict better, but not the implicit channel").

The report also already scopes the evidence. It says "Opus" in the bullet itself and calls the cross-contrast comparison "exploratory" in the next sentence. The one-judge/one-agent design is a general limit on generalizing. It

## Passages rewritten after audit waves 1-2: §1 (table and closing paragraph), §7 item 1, §9, §10

- **UPHELD** (OVERSTATED, major): "experiments/audit/judge_tool_audit.py parses the transcript of every judge in Exp 1-4 and 6-8, Haiku and Opus"
  - Source: experiments/audit/judge_tool_audit.py (ROOT = .../subagents/workflows, glob f"{ROOT}/*/agent-*.jsonl"); experiments/audit/judge_tool_audit.txt line 1; experiments/hindsight/PREREG.md Deviations (b), lines 96-101
  - Auditor: The script reads only transcripts under subagents/workflows/<workflow>/. Its output counts 174 hindsight transcripts. Exp 1-2 had 96 batches per judge plus 10 Exp 2 batches, so at least 202 judge runs. The Exp 1 PREREG records stray calls by Haiku batches b005 (list_events on the parent session, which 'could in principle have shown other judges' activity'), b009 (listed its own output directory), b010 (send_message) and b012 (reminder). None of these appear in judge_tool_audit.txt, whose hindsight entries are all b023 or later. The session's transcripts show why: the first Exp 1 batches (b000-b013, both judges, 31 transcripts) sit at the top level of subagents/, outside the glob. So the integrity audit does not cover the earliest Exp 1 judges. For those judges, the 'no judge listed ... another judge's output' claim and the 'stray tool calls are listed there' claim rest only on the PREREG note.
  - Verifier: The flag holds. experiments/audit/judge_tool_audit.py defaults ROOT to .../subagents/workflows and only globs f"{ROOT}/*/agent-*.jsonl", so it reads only transcripts launched by a workflow. Line 1 of experiments/audit/judge_tool_audit.txt counts 752 judge transcripts (dashboard 95, implicit 230, debias 133, hindsight 174, implicit7 70, decisions 50). Every hindsight entry in its flagged list is batch b023 or later.

I parsed the top level of .../subagents/agent-*.jsonl, which the glob skips. It holds 31 transcripts whose prompts name /home/user/data/hindsight/. Most are Exp 1 judges for batches b000-b013, with both the inline-prompt and the JUDGE_INSTRUCTIONS styles. Several of them made stray calls the audit never saw:
- send_message: b002, b004, b010
- list_events: b005
- send_later and delete_trigger: b012

These match the calls recorded in experiments/hindsight/PREREG.md Deviations (b), lines 96-101. The audit .py, the audit .txt and the other files in experiments/audit/ say nothing about these top-level transcripts.

I found no committed source that supports "every judge in Exp 1-4 and 6-8". For the earliest Exp 1 judges, the integrity claims rest only on the PREREG note. The claim is overstated as the flag says.
  - Fix: experiments/audit/judge_tool_audit.py parses the transcripts of the workflow-launched judges in Exp 1-4 and 6-8, Haiku and Opus (752 transcripts; output: experiments/audit/judge_tool_audit.txt). It does not parse the first Exp 1 batches (b000-b013), which ran before the workflow scripts and whose transcripts sit outside its glob. Their stray calls (b005 list_events after its labels were written, b009 directory listing, b010 send_message, b012 reminder) are recorded only in experiments/hindsight/PREREG.md Deviations (b).

- **UPHELD** (MISMATCH, minor): "Six reads of guessed item paths failed because the files do not exist."
  - Source: experiments/audit/judge_tool_audit.txt (final run, commit 05564c2): 'item files read that are not on the judge's own batch list: 7', seven OFF-LIST lines, and note 'The 7 off-list item reads are guessed paths to files that do not exist'
  - Auditor: 7 off-list reads, all of files that do not exist. The count was 6 in the wave-2 run (commit 5a8f86a). The final rerun after the Exp 6-Opus judges added implicit batch o055 (item_1c3d5bcc.md).
  - Verifier: The flag is correct. In the committed experiments/audit/judge_tool_audit.txt, last changed in commit 05564c2 and the same at HEAD, line 5 reads "item files read that are not on the judge's own batch list: 7". Lines 55-61 list seven OFF-LIST entries, all with file_exists False. The seventh is Exp 6-Opus batch o055, which read /home/user/data/implicit/items/item_1c3d5bcc.md. The note at line 75 says "The 7 off-list item reads are guessed paths to files that do not exist". The count of 6 appears only in the earlier wave-2 version of the file (git show 5a8f86a, line 5 and line 73). The report's sentence sits in a paragraph saying the audit covers "every judge in Exp 1-4 and 6-8, Haiku and Opus", so it describes the final run, where the count is 7. REPORT.md line 656 repeats "Six", but that file is the report being checked, not an independent source. No committed source supports 6 for the final audit scope.
  - Fix: Seven reads of guessed item paths failed because the files do not exist.

- **UPHELD** (OVERSTATED, minor): "can expose the
twins and branch points needed to test all three, with no labels and no extra rollouts, whenever the logs hold repeated
runs of the same task"
  - Source: experiments/hindsight/PREREG.md lines 15-24; research/notes/redteam_methods.md line 64; experiments/audit/CLAIMS_AUDIT_wave2.md §7 (TrajectoryStore flag, upheld); report §7 item 2
  - Auditor: The study's twins share byte-identical commands and observations, but their free-text thoughts differ: they are identical in only 5.8% of prefix steps, which is why donor thoughts are spliced in. Item-level content hashes of whole assistant messages would therefore not give these runs the same hash sequence. The report's own §7 item 2 says finding twins is a join 'provided the key is the commands and observations rather than whole assistant messages'. The §1 sentence implies that the stored hash sequence alone exposes them, which contradicts §7.
  - Verifier: I couldn't find a committed source that supports the §1 passage as written. The flag holds as a minor overstatement.

1. **What a twin is.** experiments/hindsight/PREREG.md lines 15-24 defines twins by byte-identical commands and observations. It says the twins' free-text thoughts in steps 1..k "are not byte-identical, because sampling makes them differ", which is why donor thoughts are spliced in. research/notes/redteam_methods.md line 64 adds that the twins' own Phase-1 thoughts are identical in only 5.8% of prefix steps.

2. **What TrajectoryStore stores.** The only committed description is research/notes/r2_judgment_product_hiring_investors.md line 25. It says TrajectoryStore content-hashes items (message, tool call, tool result), stores each item once, and keeps an ordered hash list per LLM call. Twins' assistant messages differ, so their hash sequences differ too.

3. **How §1 reads.** Right after the quoted text, §1 explains the mechanism: "runs that share an identical prefix share the same hash sequence". Read together, the paragraph says the stored hash sequence exposes these twins. It doesn't, for twins of the kind the study uses.

4. **The report contradicts itself.** §7 item 2 says finding twins is a cheap join only "provided the key is the commands and observations rather than whole assistant messages (the sampled reasoning text differs between twins)". That wording came from the fix to a flag upheld in experiments/audit/CLAIMS_AUDIT_wave2.md (lines 197-210).

**
  - Fix: can expose the
twins and branch points needed to test all three, with no labels and no extra rollouts, through a join keyed on commands and observations (not whole assistant messages, whose sampled reasoning differs between twins), whenever the logs hold repeated
runs of the same task

- **UPHELD** (OVERSTATED, minor): "Opus leaks implicitly as much as Haiku on quality (Exp 6)"
  - Source: experiments/implicit/results/summary_exp6_opus.md, O2 table; experiments/implicit/PREREG_exp6_opus.md (O2 reading: 'O2 > 0 means the stronger judge leaks less')
  - Auditor: On the same 350 pairs, Haiku S-F on quality is +0.217 and Opus +0.266. Haiku - Opus = -0.049 [-0.166, +0.071]. The pre-registered O2 test found no detectable difference, and the CI allows Opus to leak up to about 0.07 less than Haiku, roughly a third of Haiku's effect. No equivalence test was run.
  - Verifier: I checked experiments/implicit/results/summary_exp6_opus.md (O2 table) and experiments/implicit/PREREG_exp6_opus.md. On the same 350 Exp 6 pairs, Haiku's quality (q1) S-F is +0.217 and Opus's is +0.266. Haiku - Opus is -0.049 [-0.166, +0.071]. The pre-registration defines only O2 as a paired bootstrap CI and reads it one way: "O2 > 0 means the stronger judge leaks less." It sets no equivalence margin and runs no TOST. A git grep for "equivalen" or "TOST" under experiments/implicit finds nothing.

The data therefore show two things: the leak is not detectably smaller for Opus, and Opus's point estimate is higher. They do not show the two leaks are the same size. The CI's upper bound (+0.071) still allows Opus to leak about 0.07 less than Haiku, roughly a third of Haiku's +0.217.

The strongest case against the flag is that Opus's point estimate is above Haiku's. Read as "at least as much", the sentence matches the point estimates. Read as a stated equality, it goes beyond what the test can show.

The same sentence also appears in the committed REPORT.md:577, page/index.html:1230 and README.md:17 ("as much as Haiku does on quality"). Those are copies of the claim, not evidence for it. The report's own §3.3 uses the careful wording: "Haiku's leak is not detectably different (−0.05 [−0.17, +0.07])". No committed source supports equivalence, so the flag stands as a minor overstatement.
  - Fix: Opus's implicit leak on quality is not detectably smaller than Haiku's (Opus +0.27 vs Haiku +0.22 on the same 350 pairs; Haiku − Opus −0.05 [−0.17, +0.07]) (Exp 6).

- **UPHELD** (OVERSTATED, minor): "Exposure length makes any any-step label look harmful."
  - Source: experiments/immortal/RESULTS.md TL;DR items 1-2 and 'Mechanism' section
  - Auditor: A label that can fire at any step piles up on long runs, which tend to fail. A coin-flip label is a false 'failure driver' in 200/200 draws, at -7.3pp naive and -2.09pp within-task. This biases any-step labels toward looking harmful, but not every label ends up looking harmful: within-task FE flag 8 of 10 real behaviors as harmful, while ran_tests (+2.80) and claimed_fixed (+2.71) come out beneficial. All of this is for one agent (Llama-3.1-70B).
  - Verifier: No committed source supports the claim as written. The quote is "Exposure length makes any any-step label look harmful." It appears only in the report's own copies (REPORT.md:111 and page/index.html:251). The section it cites, REPORT.md §4.1, shows a bias in that direction, not that every such label ends up looking harmful.

What experiments/immortal/RESULTS.md says:
- **Mechanism section:** a label that can fire at any step "piles up on long runs, which tend to be failures. This happens even within a task." That describes a direction of bias, not a guaranteed outcome.
- **TL;DR item 1:** a coin-flip label is a false failure driver in 200 of 200 draws, at −7.3pp naive and −2.09pp within-task. This supports a bias toward "harmful".
- **TL;DR item 2:** within-task fixed effects flag all 10 real behaviors, but only 8 as harmful. ran_tests and claimed_fixed come out beneficial even under landmarks (+2.80 and +2.71).
- **Onset-permuted table:** these are null labels that keep their real timing. Naive estimates for created_repro (+1.69), ran_tests (+3.54, flagged in 98.5% of draws) and claimed_fixed (+9.00) point toward benefit. Within-task means are all negative, but some are about zero and rarely flagged: created_repro is −0.01, flagged in 1.0% of draws, and no_matches≥3 is flagged in 4.0%.

So exposure length biases any-step labels toward looking harmful, but it does not make every such label look harmful. The universal "makes any ... look harmful" is overstated. All of this evi
  - Fix: Exposure length biases any label that can fire at any step toward looking harmful (even a coin-flip label is flagged as a failure driver).

- **UPHELD** (OVERSTATED, minor): "branch-point natural experiments in passive logs as a *causal-validity yardstick for judges and analytics*,
    with held-out calibration"
  - Source: research/notes/novelty_hindsight_exchange_rates.md, Bottom-line table row C5 and C5 verdict (lines ~197-207); line 192 (offline-to-online calibration listed as prior work)
  - Auditor: The audit's novel part (i) is 'A judge-validity metric ... estimated passively from exact-history branch points in production logs ... set against agreement-based validation'. It does not assess use as a yardstick for analytics, and it does not assess held-out calibration. It lists offline-to-online 'exchange rate' calibration (2609.25408, 2309.07893, 2606.17165) as existing work. It also warns that 'agreement-based validation ranks judges backwards' is not shown. The section is introduced as 'From the novelty audit', but the audit did not cover these additions.
  - Verifier: The flag is upheld but needs one narrowing. The main audit, research/notes/novelty_hindsight_exchange_rates.md (the "78 arXiv queries" audit named in the section's lead-in), rates the novel part of C5 as (i) "Using exact-history branch-point natural experiments in passive production logs to validate judges, as a causal-validity metric set against agreement" (Bottom-line table and lines ~205-211). It does not mention analytics or held-out calibration. It lists offline-to-online "exchange rate" calibration (2609.25408, 2309.07893, 2606.17165) as existing work (line 194). The only held-out result it mentions (line 211) is a caveat (NE minus judge = -0.8 pp), not a novelty finding.

Narrowing: the "analytics" half of the claim does have committed support, just not from that audit. research/notes/novelty_check_natural_experiments.md, "Residual novelty, stated precisely", item 3 (lines ~124-131), names "Its use as an observability / behavior-analytics instrument" as residual novelty and gives the dashboard-confounding demonstration. So the flag's statement that the use for analytics was not novelty-assessed is wrong. It was assessed, in a second note.

Held-out calibration: I grepped both novelty notes and novelty_implicit_channel.md. None assesses held-out calibration of branch-point effects as new; the only calibration they cite is prior work. Because "with held-out calibration" sits under "From the novelty audit ... New" with no caveat, the claim as written is overstated. Items 
  - Fix: branch-point natural experiments in passive logs as a *causal-validity yardstick for judges* (novelty-audited) *and analytics* (rated residual novelty in a separate check, research/notes/novelty_check_natural_experiments.md); the held-out calibration (§5.1) was not novelty-audited

## README.md, appended at the end of the snapshot

- **UPHELD** (OVERSTATED, major): "Their effect estimates are calibrated on held-out tasks (slope ≈ 0.9), where dashboard-style estimates are not (0.04-0.14)."
  - Source: REPORT.md §5.1 and TL;DR 3 ('Out-of-sample calibration of branch-point class effects on Llama-3.1 SWE-agent runs: slope 0.90-0.96'); §5.3 and experiments/replication_openhands/RESULTS.md lines 22 and 52
  - Auditor: The slope of about 0.9 is for the Llama-3.1 SWE-agent only. For the second agent (Qwen3-Coder-480B on OpenHands), joint class effects do not transfer: held-out slope 0.07 (SE 0.30), or −0.19 (SE 0.89) with exact keys. The README states calibration as a general property of natural experiments.
  - Verifier: The flag is correct. The README states held-out calibration (slope ≈ 0.9) as a general property of branch-point natural experiments, but every committed source limits that slope to the Llama-3.1 SWE-agent runs.

- **REPORT.md TL;DR line 53:** "Out-of-sample calibration of branch-point class effects on Llama-3.1 SWE-agent runs: slope 0.90-0.96."
- **REPORT.md §5.1 table (lines 460-464):** the slope comes only from Llama-3.1 8B/70B/405B pooled (0.96 ± 0.23) and Llama-70B alone (0.89-0.90 ± 0.12). The 0.04-0.14 range for dashboard-style estimates also comes from Llama only.
- **REPORT.md §5.3 line 522**, for the second agent (Qwen3-Coder-480B on OpenHands): "Held-out slope: 0.07 ± 0.30 (−0.19 ± 0.89 with exact keys)."
- **experiments/replication_openhands/RESULTS.md line 22:** "Joint class effects do not transfer out of sample: held-out slope 0.07 (SE 0.30)."
- **Same file, line 52 (R4):** "...so there is no transferable signal. Llama 0.90 (SE 0.12)."

The only committed text that comes close to the README's wording is REPORT.md lines 16-17, the abstract: "Their effect estimates are calibrated on held-out tasks (slope 0.90-0.96...)". It is also unscoped, so it does not settle the question independently. Its numbers come from the Llama-only §5.1 table, and the report's own Exp 5 contradicts it as a general claim.

I found no committed source showing calibration for the second agent. The claim is therefore overstated as written.
  - Fix: For the Llama-3.1 SWE-agent, their effect estimates are calibrated on held-out tasks (slope 0.90-0.96), where dashboard-style estimates are not (0.04-0.14). For a stronger agent (Qwen3-Coder on OpenHands), branch effects were near zero and did not transfer (held-out slope 0.07 ± 0.30).

- **UPHELD** (MISMATCH, major): "Every experiment folder has a `PREREG.md`, committed before any label was collected or any outcome association was computed."
  - Source: experiments/immortal/PREREG.md lines 6-14; experiments/provable_nulls/PREREG.md lines 3-5; ls experiments/; git log (0bf472d, d3aa4b8 pilots at 01:25-01:40 UTC, before any PREREG)
  - Auditor: The immortal-steps PREREG lists outcome associations already known from an unreviewed pilot (noise label −7.66 pp, within-task −2.17 pp, create_repro −3.2 pp, held-out slopes 0.86 vs 0.16). The provable-nulls PREREG says the pilot summary of null-feature associations was already known. experiments/pilot/, experiments/temporal_pilot/ and experiments/twins/ have no PREREG.md, and neither do audit/, judge_instructions/ or labels/. The reproduce-first reversal the README highlights was found in an un-preregistered pilot (commit 0bf472d). Exp 5's pre-registered replication of it was untestable (0-1 nodes).
  - Verifier: I found no committed source that supports the README sentence as written, so the flag stands.

1. **Not every experiment folder has a PREREG.md.** `ls experiments/` shows that `pilot/`, `temporal_pilot/`, `twins/`, `audit/`, `judge_instructions/` and `labels/` have none. A PREREG exists only in hindsight, decisions, dashboard, replication_openhands, implicit (which also has `PREREG_exp7.md` and `PREREG_exp6_opus.md`), debias, immortal and provable_nulls. The reproduce-first finding the README highlights first appears in the un-preregistered pilot commit 0bf472d (01:25 UTC). The earliest PREREG commit is hindsight's, at 02:20 UTC.

2. **Some outcome associations were already computed before writing.** `experiments/immortal/PREREG.md` lines 6-12 have a "Known in advance (unreviewed pilot)" section. It lists naive −7.66pp, within-task −2.17pp, create_repro −3.2pp, and held-out slopes of 0.86 vs 0.16. `experiments/provable_nulls/PREREG.md` lines 3-5 say the pilot summary was already known.

3. **The provable-nulls PREREG was not committed before its analysis.** `git log` shows `experiments/provable_nulls/PREREG.md` was first added in 7ec08a4 (21:19 UTC). That is the same commit that added its `results/` (labels.csv, metrics.csv, summary.md). It was not in 772af85 (03:13), although that commit's message mentions "pre-registrations". The file's hash was recorded in `results/prereg_sha256.txt`, stamped 03:15:15Z, and it still matches the current file. So the file is tamper-evident, 
  - Fix: Each numbered experiment (Exp 1-8) has a `PREREG.md` committed before its labels were collected. The immortal-steps and provable-nulls studies are also pre-registered, but their plans list pilot outcome associations that were already known. The provable-nulls plan was committed together with its results; its SHA-256 had been recorded beforehand in `results/prereg_sha256.txt`. The pilot folders (`experiments/pilot/`, `experiments/temporal_pilot/`), where the reproduce-first finding was first seen, were not pre-registered. Deviations are appended to each plan and listed in the results.

- **UPHELD** (MISMATCH, minor): "Deviations are appended to it and listed in the results."
  - Source: REPORT.md §9; experiments/immortal/PREREG.md line 4; experiments/provable_nulls/PREREG.md §12; experiments/replication_openhands/RESULTS.md line 55
  - Auditor: Deviations are appended to the PREREG only for Exp 1, 3, 4, 6, 6-Opus, 7 and 8. Exp 5, the immortal-steps study and the provable-nulls study list them only in their RESULTS.md files.
  - Verifier: I found no committed source that supports the claim as written. I checked every PREREG for a "Deviations" section.

- **Six PREREGs have one appended:** experiments/hindsight/PREREG.md:91, decisions/PREREG.md:58, dashboard/PREREG.md:49, implicit/PREREG.md:66, implicit/PREREG_exp6_opus.md:25, implicit/PREREG_exp7.md:35 and debias/PREREG.md:44. Together these cover Exp 1, 3, 4, 6, 6-Opus, 7 and 8.
- **Three PREREGs do not:**
  - experiments/replication_openhands/PREREG.md (Exp 5) has no deviation section and never uses the word. Its deviations are only in replication_openhands/RESULTS.md:55.
  - experiments/immortal/PREREG.md:4 says "Any change is listed under 'Deviations' in RESULTS.md". That list is at immortal/RESULTS.md:283.
  - experiments/provable_nulls/PREREG.md §12 (line 245) says changes are reported "in RESULTS.md under 'Deviations'". That list is at provable_nulls/RESULTS.md:215.
- **REPORT.md agrees with the flag.** Lines 636-638 say deviations are appended to the pre-registrations of Exp 1, 3, 4, 6, 6 with Opus, 7 and 8, and that Exp 5, the immortal-steps study and the provable-nulls study list theirs in their RESULTS.md files.

So the README's statement that deviations are "appended to it" (the folder's PREREG) is wrong for 3 of the 9 pre-registered studies.
  - Fix: Deviations are appended to it for Exp 1, 3, 4 and 6-8; Exp 5, the immortal-steps study and the provable-nulls study list theirs under "Deviations" in the folder's RESULTS.md.

- **UPHELD** (MISMATCH, minor): "Each `analyze*.py` reproduces the tables from those labels."
  - Source: experiments/hindsight/analyze.py l.17-35; experiments/implicit/analyze.py l.70-71; experiments/debias/analyze_exp8.py l.62-64; experiments/dashboard/analyze_dashboard.py l.6-13; experiments/decisions/analyze_decisions.py l.23-31
  - Auditor: The analyze scripts read raw judge JSON from /home/user/data/<exp>/out/<model>/*.json and keys from /home/user/data/<exp>/key.parquet. Neither is committed. They do not read the committed experiments/labels/*.csv.gz, so a reader with only the repository cannot rerun them from 'those labels'.
  - Verifier: I could not find a committed source that supports the README line as written. Every judge-based analyze script reads raw judge JSON and key parquet files from /home/user/data, and none of those files are in git:
- experiments/hindsight/analyze.py (l.17, 34-35): D="/home/user/data/hindsight", key.parquet, out/<model>/b*.json
- analyze_exp2.py (l.7-11): exp2_key.parquet, out/exp2/e*.json
- experiments/implicit/analyze.py (l.22, 70-71), analyze_exp6_opus.py (l.28-34, 63-65) and analyze_exp7.py (l.16, 32, 54-55): /home/user/data/implicit, /home/user/data/implicit7 and /home/user/data/hindsight
- experiments/debias/analyze_exp8.py (l.31, 62-64)
- experiments/dashboard/analyze_dashboard.py (l.6, 12-14)
- experiments/decisions/analyze_decisions.py (l.23-32, 141, 166, 176, 220): also reads /home/user/data/derived/*.parquet

No analyze script reads experiments/labels/*.csv.gz; a grep for "labels/" in .py, .sh and .md files finds only the README and export_labels.py. export_labels.py goes the other way: it reads the same /home/user/data JSON and keys and writes the csv.gz files as an "audit trail" (its docstring). The results/labels_<model>.csv files in each experiment folder are written by the analyze scripts (for example, analyze.py l.226 and analyze_dashboard.py l.75), not read by them.

So "those labels" (experiments/labels/ and the results folders, named in the sentence just before) are outputs and audit copies, not the scripts' inputs. Someone with only the repository cannot reru
  - Fix: Each judge experiment's `analyze*.py` reproduces its tables from the raw judge outputs and item keys under `/home/user/data/<exp>/` (`out/<model>/*.json` and `key.parquet`, not committed; rerun `build_*.py` to regenerate the items). The same labels, joined to their keys, are committed in `experiments/labels/` as an audit trail, but the scripts do not read them.

- **UPHELD** (MISMATCH, minor): "The instructions every judge subagent followed, verbatim"
  - Source: experiments/judge_instructions/README.md table; /home/user/data/hindsight/EXP2_INSTRUCTIONS.md
  - Auditor: The folder holds instructions for Exp 1, 3, 4, 6 (and 6-Opus), 7 and 8 only. The Exp 2 Opus rubric miner followed /home/user/data/hindsight/EXP2_INSTRUCTIONS.md, which is not copied into the repository.
  - Verifier: The flag is correct. Nothing committed in the repository supports "every".

- experiments/judge_instructions/ holds six instruction files: hindsight.md, decisions.md, dashboard.md, implicit.md, implicit7.md and debias.md. Its README table covers Exp 1, 3, 4, 6 (including the Opus run), 7 and 8. hindsight.md is byte-identical to /home/user/data/hindsight/JUDGE_INSTRUCTIONS.md, which is the Exp 1 file.
- The Exp 2 subagents followed a different file, /home/user/data/hindsight/EXP2_INSTRUCTIONS.md (the "mining rubric items ... from pairs of runs" prompt that writes to out/exp2/). `git ls-files` shows no copy of it in the repository.
- The repository itself treats Exp 2 as a judge experiment. experiments/hindsight/results/summary_exp2.md is headed "Experiment 2: ... (judge = opus)", and experiments/audit/judge_tool_audit.py describes its scope as "every judge subagent transcript (Exp 1-4, 6, 7, 8 ...)".
- Exp 5 (experiments/replication_openhands) uses no judge subagents, so Exp 2 is the only judge experiment left out.
- Line 60 of the main README says the judges' "instructions are copied in experiments/judge_instructions/", which repeats the overstatement rather than supporting it.
  - Fix: The instructions the judge subagents followed, verbatim (every judge experiment except Exp 2, whose rubric-miner instructions are in /home/user/data/hindsight/EXP2_INSTRUCTIONS.md)

- **UPHELD** (OVERSTATED, minor): "Telling the judge to ignore the outcome removes about a quarter of the stated-verdict leak and no detectable
     part of the implicit one."
  - Source: REPORT.md §3.4 Exp 8 table and bullets; §7 item 1
  - Auditor: The roughly one-quarter reduction is for the explicit quality leak only (ratio 0.72 [0.52, 0.97]; drop +0.16 [+0.02, +0.30]), the only reduction whose CI excludes zero. For the stated-verdict on-track leak, ratio 0.65 [0.31, 1.09] is not significant (§7: 'no detectable change on on-track'). Exp 8 used one judge, Haiku.
  - Verifier: I could not find a committed source that supports the README line as written. The README says the instruction "removes about a quarter of the stated-verdict leak" with no qualifier. The Exp 8 data only support that for the quality label.

- **What the data show.** In experiments/debias/results/summary_exp8_haiku.md, the X1 explicit swap gives:
  - q1 (quality): ratio 0.72 [0.52, 0.97], drop +0.158 [+0.017, +0.300]. This is the only reduction whose CI excludes zero.
  - q3 (on-track): ratio 0.65 [0.31, 1.09], drop +0.067 [-0.013, +0.150]. This is not significant.
  - The implicit leak (X2) shows no detectable change: q1 ratio 0.99 [0.51, 1.98], q3 ratio 0.68 [0.17, 1.52]. That half of the README line is supported.
- **REPORT.md agrees with the narrower reading.**
  - §2 (lines 47-49) says "cut the explicit quality leak by about a quarter".
  - §3.4 (line 344) calls the quality drop "the only process-label reduction whose CI excludes zero" and notes there was one judge, Haiku.
  - §7 item 1 (lines 578-580) says "With Haiku, it trims the stated-verdict leak on quality by about a quarter (ratio 0.72 [0.52, 0.97]) and makes no detectable change on on-track or on the implicit leak."
- **The same wording was already corrected once.** experiments/audit/CLAIMS_AUDIT_wave2.md (lines 229-238) upheld a flag against that §7 sentence, which also lacked the quality and one-judge qualifiers, and that fix was applied to REPORT.md. The README repeats the broad version.
- **Other files.** resea
  - Fix: With Haiku, telling the judge to ignore the outcome trims the stated-verdict leak on quality by about a quarter (ratio 0.72 [0.52, 0.97]). It makes no detectable change on on-track or on the implicit leak.

- **Rejected** (OVERSTATED, minor): "A stronger judge (Opus) resists the stated verdict better, but not the implicit channel: with no outcome stated it
     shifts identical early steps as much as Haiku does on quality (pre-registered, 470 twin pairs)."
  - Source: REPORT.md §3.1 (Opus bullets) and §3.3 Opus table; experiments/implicit/PREREG_exp6_opus.md (O1, O2)
  - Auditor: 'Resists the stated verdict better' rests on an exploratory comparison with no formal test (§3.1). The pre-registered judge comparison (O2) is on the 350 Exp 6 pairs, not 470: Haiku − Opus on quality is −0.049 [−0.166, +0.071], i.e. not detectably different, not shown to be equal. The 470-pair figure is O1, Opus's own leak (+0.262).
  - Verifier: I'm not upholding the flag. Committed files support the README sentence as written.

1) "Shifts identical early steps as much as Haiku does on quality (pre-registered, 470 twin pairs)" is supported by:
   - experiments/implicit/results/summary_exp6_opus.md, O1: Opus pooled 470-pair quality leak is +0.262 [+0.204, +0.319], Holm p ≈ 0. This is the primary test in PREREG_exp6_opus.md.
   - experiments/implicit/results/summary_haiku.md, P1: Haiku's leak on the same 470 pooled pairs is +0.189 [+0.100, +0.274], also the pre-registered primary test.
   - So both shifts are pre-registered, both are on 470 twin pairs, and Opus's point estimate is higher. "As much as" does not claim the two are equal.
   - The paired O2 comparison on the 350 Exp 6 pairs gives Haiku − Opus = −0.049 [−0.166, +0.071]. That rules out Haiku exceeding Opus by more than about 0.07, which backs "as much as" rather than undercutting it.
   - The parenthetical can fairly be read as labelling the Opus measurement, which is pre-registered and on 470 pairs.
   - REPORT.md says the same thing nearly word for word. TL;DR item 2 (line 42): "Opus, the stronger judge, leaks as much on quality: +0.26 and +6.2 pp (Holm p ≤ 4e-5)", on 470 pairs. §7 (line 577): "Opus leaks implicitly as much as Haiku on quality (Exp 6)."

2) "Resists the stated verdict better" is supported by:
   - experiments/hindsight/results/summary_haiku.md: Haiku's explicit swap on quality is +0.571 [+0.475, +0.671].
   - REPORT.md §3.1 Opus table and 

- **Rejected** (OVERSTATED, minor): "They found that a practice the agent's own prompt endorses, "reproduce the bug first", lowers one agent's resolve rate."
  - Source: REPORT.md §5.2 and TL;DR 3; git commit 0bf472d (pilot)
  - Auditor: The effect is local: at decision nodes where sibling runs split between creating a reproduction script and searching, creating the script lowers the resolve rate by 4.4 pp [2.8, 6.2] compared with searching (394 nodes, Llama-3.1-70B SWE-agent). It was found in a pilot, and the pre-registered replication on a second agent (Exp 5) was untestable.
  - Verifier: The README sentence names "one agent", does not claim the effect generalizes, and gives no number. It is a short paraphrase of claims that committed sources make in the same form. (1) The REPORT.md abstract (lines 17-18) says "writing a reproduction script instead of searching lowers one agent's resolve rate by 4.4 pp". TL;DR 3 (lines 56-58) says "For a Llama-3.1-70B SWE-agent, writing a reproduction script as the next action, as its own prompt tells it to, *lowers* the resolve rate by 4.4 pp [2.8, 6.2]". §5.2 quotes the prompt: "Always start by trying to replicate the bug". (2) The flag says the effect exists only against searching, but committed results show harm against all sibling actions too. In experiments/immortal/results/referee_classes.csv, create_repro scores NE = −2.61 ± 0.42 pp against all siblings at the same node (32,817 rows), −3.58 pp with joint node fixed effects, and −4.14 pp at decision nodes. REPORT.md's behavior report card (§5.1) calls it "the most clearly harmful choice at branch points (−2.6 ± 0.4)". experiments/immortal/RESULTS.md also gives a landmarked estimate of −1.72 pp [−2.42, −1.03], says only created_repro's harm is consistent with a real effect, and reports a pooled Llama 8B/70B/405B estimate of z = −8.3. (3) Calling it "found in a pilot" is misleading. It was first seen in the pilot (commit 0bf472d, experiments/pilot/PILOT_FINDINGS.md, −8.9 pp, z = −6.4), but the full analyses above confirmed it. Only the mechanism is marked "(pilot)" in §5.

- **UPHELD** (OVERSTATED, minor): "Ideation tournament (54 ideas, ranked)"
  - Source: ideas/tournament_A.json (24 clusters, 24 score entries); REPORT.md §9
  - Auditor: The 54 ideas were grouped into 24 clusters. Each cluster was scored and ranked on its best representative. Individual ideas were not ranked.
  - Verifier: ideas/tournament_A.json has 24 clusters, and their member lists add up to 54 ideas. It has 24 'scores' entries, one for each cluster's representative idea, and a 'top12' list ranked 1 to 12 (cluster C7, then C8, and so on). notes[0] says: "Each of the 24 clusters is scored once, on its best representative." The other 30 ideas appear only as cluster members, with no score or rank of their own.

Nothing else committed ranks all 54 ideas. ideas/INDEX.md, "Idea index (54 ideas)", lists each idea's self-scores but no ranking. ideas/TOURNAMENT_BRIEF.md has no ranking either. REPORT.md lines 642-643 already describe the tournament correctly: "54 ideas grouped into 24 clusters, each cluster scored and ranked on its best representative". An earlier audit upheld the same flag (experiments/audit/CLAIMS_AUDIT_wave2.md, lines 329-333).

The only committed text that matches "54 ideas, ranked" is README.md line 48, an author summary that the JSON contradicts. All 54 ideas went into the tournament, so the count is right. "Ranked" overstates it, because only the 24 cluster representatives were scored and ranked.
  - Fix: Ideation tournament (54 ideas in 24 clusters; clusters scored and ranked on their best representative)

## Notes on how the upheld fixes were applied (coordinator)

- **§9 judge integrity.** Instead of narrowing the claim to the workflow-launched judges, the audit script was extended
  to the 28 Exp 1 judges launched one by one (b000-b013, both models) and rerun: 780 judge transcripts in all. The one
  call that touches an output location is Haiku b009's listing of file names in its own output directory (already in
  the Exp 1 pre-registration's deviations). The text now says so, and seven failed guessed reads.
- **README "every judge subagent".** The Exp 2 rubric-miner instructions were copied into
  experiments/judge_instructions/exp2_rubric_miner.md, and the index notes that the first Exp 1 batches got the same
  wording inline.
- **TL;DR Opus sentence.** Applied as "Told the verdict, Opus moves less than Haiku (exploratory, not formally tested).
  Told nothing, it still shifts the same steps...", and the length and placebo checks are now attributed to Haiku only.
- The same "not detectably smaller than Haiku's" wording was also applied to the README's Opus line.
- Other fixes were applied as suggested, with minor rewording.
