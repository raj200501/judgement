# R3: Statistically valid inference and search with noisy LLM judges (literature as of 2026-12-09)

**Provenance.** Most details below come from arXiv abstract pages or proceedings pages. **[full]** marks papers whose full text I read in part (MultiPPI, PPRM, Who Drifted). **[snippet]** marks items I know only from search snippets. Many 2026 items are recent preprints, some single-author, so treat their claims as unreplicated. The web-search budget that all agents share ran out mid-review. After that I checked database-systems IDs by fetching arXiv abstracts directly. I could not run the planned last searches, for example PPI with knockoffs and small-area estimation, so the "could not find" claims in G7 and G8 rest on less searching than the others.

**How Judgment's setup maps onto this literature.** There are three tiers of labeler:
- T0: a System One model that runs on every span or trace.
- T1: an agent judge, run on a sample or on escalated cases.
- T2: a human or customer label, which is rare.

There are four kinds of target:
1. The prevalence of behavior *b* in slice *s* during window *t*.
2. An alarm when that prevalence moves.
3. The result set returned by behavior-indexed search.
4. The association between a behavior and an outcome.

Almost everything below is a two-phase-sampling difference/AIPW estimator. The estimate is the mean of the proxy over everything, plus the mean of (gold − proxy) over a probability sample. The methods differ in three ways: what is adaptive, whether validity is anytime, and what the guarantee is measured against (human truth or an oracle model).

## 1. The prediction-powered inference (PPI) family

- **PPI.** Angelopoulos, Bates, Fannjiang, Jordan, Zrnic, *Science* 2023 (arXiv 2301.09633). Gives valid confidence intervals for convex M-estimands (means, quantiles, GLM coefficients) from *n* gold labels plus *N* predictions, whatever the predictor. Handles covariate shift with known weights, and label shift for a restricted set of estimands. *Relevance:* the baseline for "prevalence with error bars". The gold labels must come from the distribution being estimated.
- **PPI++.** Angelopoulos, Duchi, Zrnic 2023 (2311.01453). A power-tuning weight λ makes it asymptotically never worse than using gold labels alone, so the estimator automatically down-weights a bad System One judge.
- **Cross-PPI.** Zrnic & Candès, *PNAS* 2024 (2309.16598). Fits the predictor on the labeled data by cross-fitting, so judges can be fine-tuned on the same human labels used for debiasing.
- **Other variants.** PPBoot (Zrnic 2024, 2405.18379) is a bootstrap version. Recalibrated PPI (Ji, Lei, Zrnic, 2501.09731) learns an optimal imputed loss and connects PPI to the surrogate-outcome literature.
- **Stratified PPI.** Fisch, Maynez, Hofer, Dhingra, Globerson, Cohen, NeurIPS 2024 (2406.04291). Sets λ and the label allocation per stratum, and gains a lot when autorater quality varies across strata. *Relevance:* stratify by trace length, task type, customer, or judge confidence.
- **Active statistical inference.** Zrnic & Candès, ICML 2024 (2403.03208). Labels each item with probability proportional to model uncertainty, then inverse-weights. Validity is asymptotic, including when the model is updated batch by batch.
- **Confidence-driven inference.** Gligorić, Zrnic, Lee, Candès, Jurafsky, NAACL 2025 (2408.15204). Uses the LLM's stated confidence to pick which items go to humans, and needs more than 25% fewer human labels. *Relevance:* a direct template for "escalate the uncertain traces".
- **Model evaluation and ranking.**
  - AutoEval Done Right (Boyeau, Angelopoulos, Li, Yosef, Malik, Jordan, ICML 2025, 2403.07008) applies PPI to evaluation, including Bradley–Terry rankings.
  - Prediction-Powered Ranking (Chatzi, Straitouri, Thejaswi, Gomez-Rodriguez, NeurIPS 2024, 2402.17826) produces rank-sets with simultaneous coverage. Extensions cover adaptively collected human feedback (PP-Rank, Sargent et al., 2611.13186) and per-query ranking metrics (Divekar, 2606.05308).
  - Applied precedents: ARES (Saad-Falcon et al., NAACL 2024) and control-variate win rates (Zhou, Song, Zanette, 2502.10563).
  - *Relevance:* "which failure matters most" can be answered as a rank-set.
- **Priors.** Bayesian PPI (Hofer et al., 2405.06034) and FAB-PPI (Cortinovis & Caron, 2502.02363). FAB-PPI keeps frequentist validity while a prior on judge quality, which could come from judge-alignment history, tightens intervals.
- **Multiple predictors with different costs.**
  - **MultiPPI [full].** Cowen-Breen, Agarwal, Bates, Cohen, Eisenstein, Globerson, Fisch, 2603.27414 (ICLR 2026).
    - Estimator: a weighted sum of means over predictor subsets, with subset *I* queried *n_I* times.
    - Allocation: a second-order cone program (one budget) or semidefinite program (several budgets), with arbitrary and non-additive costs. A cascade, in which cheap raters debias expensive ones on larger samples, is a special case.
    - Guarantees: minimax optimal and asymptotically normal.
    - Limits: i.i.d. data, linear functionals of means only, allocation fixed in advance, covariance estimated from about 250 fully labeled items, about 1% under-coverage at large budgets. It does not treat sequential, clustered, or shifted data.
  - **Active MultiPPI.** Brawand et al., 2605.08429. Routes each item to a subset of predictors and samples gold labels in proportion to the residual uncertainty. Validity is asymptotic.
  - **Cost-optimal active evaluation.** Angelopoulos, Eisenstein, Berant, Agarwal, Fisch, 2506.07949. Splits the budget between a weak and a strong rater. If the weak rater is too noisy, the strong rater should always be used.
  - *Relevance:* for estimating means, the static System One → agent judge → human problem is now largely solved.
- **Anytime-valid and e-value PPI.**
  - Kilian, Cortinovis, Caron, NeurIPS 2025 (2505.18000): prediction-powered confidence sequences, asymptotically anytime-valid, on i.i.d. streams.
  - Csillag, Struchiner, Goedert, ICML 2025 (2502.04294): every e-value procedure has a prediction-powered counterpart, which is anytime-valid when the e-values form e-processes. Follow-ups give an offline conformal version (2510.16166) and an "active prediction-powered e-values" paper (NeurIPS 2026 listing [snippet]) that mixes standard and prediction-powered e-values with a bandit.
  - R-AutoEval+ (Park, Zecchin, Simeone, NeurIPS 2025, 2505.18659): finite-sample reliability guarantees, and relies less on the autoevaluator when it is inaccurate.
  - AAELI (Gao, Hu, Liu, Zhou, 2611.15197): exactly anytime-valid empirical-likelihood confidence sequences with adaptive human auditing of LLM annotations.
  - *Relevance:* a dashboard built on these can be checked continuously without inflating error rates.
- **Regression and covariates.** PPI and PPI++ already cover GLMs. Further work:
  - Predict-then-Debias (Kluger, Lu, Zrnic, Wang, Bates, 2501.18577) handles imputed covariates and weighted, stratified, or clustered gold samples, using a bootstrap.
  - Generalized PPI (Zou, Witten, Williamson, 2602.10332) covers any regular asymptotically linear estimator, including TPR, FPR and AUC, and three kinds of covariate shift.
  - Earlier post-prediction inference: Wang–McCormick–Leek (PNAS 2020) and PSPA (Miao et al., 2311.14220). Motwani & Witten (JMLR 2023) give a critique.
  - *Relevance:* answering "does a missed escalation predict churn?" when the behavior is a judge label.
- **Shift.** Label-shift-efficient inference (Lee, Ma, Zhao, JMLR 2026, 2508.17780). The conformal-imputation PPI paper (2510.16166) claims validity under continuous shift.
- **Clusters.** **Cluster-robust PPI++** (Broska & Howes, 2610.09601, Oct 2026) gives closed-form cluster-robust standard errors, handles partially labeled clusters, and tunes λ for within-cluster dependence. In the authors' TV-news application, plain PPI++ covered less than 60% of the time. It handles one level of clustering, is asymptotic, and uses a fixed design.
- **Many tasks.** Multi-task PPI (Emmenegger, Stahler, Podimata, 2605.29249) recalibrates the proxy across tasks. Gains beyond PPI++ need a nonlinear proxy-to-truth relationship. The abstract does not mention simultaneous coverage. evalstats (Arawjo, 2609.35815) provides PPI versions of nine tests and family-wise error guidance for n < 100.
- **Limits and evidence of failure.**
  - Dorner, Nastl, Hardt, ICLR 2025 (2410.13341): if the judge is no more accurate than the model being evaluated, debiasing cuts the number of gold labels needed by at most half.
  - Fiedler (2605.06939): sharing one judge calibration across the models being compared can reverse the comparison.
  - J. Li, "Frozen Judges, Moving Agents" (2609.34198): on SWE-bench and τ-bench, judge error depends on the agent version. Carrying over the old version's calibration raised comparison error from 3.8 to 19.5 points.
  - *Implication:* PPI saves roughly a factor of 1/(1−ρ²), where ρ is the correlation between judge and truth. Rare behaviors with low judge sensitivity get little benefit, and gold labels are needed for each agent version.

**How each method handles Judgment's four requirements.** (a) multiple fidelities with costs; (b) sequential monitoring or drift; (c) hierarchical data; (d) many simultaneous behaviors.

| Method | (a) | (b) | (c) | (d) |
|---|---|---|---|---|
| PPI, PPI++, Cross-PPI, PPBoot | one predictor | no | no (i.i.d.) | vector estimands, no multiplicity control |
| Stratified PPI | no | no | strata, not clusters | per stratum |
| Active inference, confidence-driven inference | one predictor plus a label policy | batch-adaptive, asymptotic | no | no |
| MultiPPI, Active MultiPPI, cost-optimal evaluation | **yes**, static or per-item allocation | no | no | one target |
| Anytime-valid PPI, PP e-values, AAELI | no | **yes** (estimation and testing) | no | e-BH possible in principle |
| PPRM (ICML 2026) | no | **yes** (alarms) | no | one loss |
| Who Drifted (2026) | 3 tiers, with the strong judge treated as truth | **yes** | no | rubric × stratum, Bonferroni |
| Cluster-robust PPI++, Predict-then-Debias | no | no | **one level** | no |
| Multi-task PPI | no | no | no | **yes** (borrows strength across tasks) |

## 2. Selective evaluation and risk-controlled judges

- **Trust or Escalate.** Jung, Brahman, Choi, ICLR 2025 oral (2407.18370).
  - Guarantee: P(the judge agrees with humans, given it does not abstain) ≥ 1−α, with probability at least 1−δ.
  - Method: the abstention threshold is set by fixed-sequence testing on a small calibration set. A "Simulated Annotators" confidence score improves coverage. A cascade from cheap to strong judges keeps the guarantee.
- **SCOPE.** Badshah, Emami, Sajjad, ICML 2026 (2602.13110). Finite-sample control of the error rate among accepted pairwise verdicts, assuming exchangeability.
- **Judge, Retrieve, or Abstain.** Same authors, COLM 2026 (2608.17994). Routes from parametric judging to retrieval-backed judging, with Clopper–Pearson error-rate control.
- **Conformal Cascade.** Dou, Lian, Li, 2607.25018. Defers to the next tier whenever the conformal prediction set has more than one answer, giving coverage of at least 1−Kα.
- **Selection with FDR control.** Conformal selection (Jin & Candès, JMLR 2023, 2210.01408) and Conformal Alignment (Gui, Jin, Ren, NeurIPS 2024, 2405.10301) select units with false-discovery-rate control. These are templates for "return traces with behavior X at FDR ≤ q".
- **Risk-control tools.** Learn-then-Test (Angelopoulos, Bates, Candès, Jordan, Lei, 2110.01052) and conformal risk control (ICLR 2024). Active, anytime-valid risk-controlling prediction sets (Xu, Karampatziakis, Mineiro, NeurIPS 2024, 2406.10490) are sequential, label-budgeted, and use a predictor.
- **Replacing annotators.** The Alt-Test (Calderon, Reichart, Dror, 2501.10970) tests whether an LLM can stand in for human annotators.

*Caveat for Judgment:* these methods certify accepted items. Prevalence computed from accepted items is biased, because abstentions concentrate on hard traces. The guarantees also assume exchangeability with the calibration set, which drift breaks.

## 3. Approximate query processing with proxies, and LLM semantic operators

- **Early proxy systems.**
  - NoScope (Kang et al., PVLDB 2017): cascades of specialized models, no guarantee.
  - Probabilistic predicates (Lu, Chowdhery, Kandula, Chaudhuri, SIGMOD 2018): cheap filters that meet a target accuracy.
  - BlazeIt (Kang, Bailis, Zaharia, PVLDB 2019): proxies as control variates for aggregates, and importance sampling for limit queries.
- **SUPG.** Kang, Gan, Bailis, Hashimoto, Zaharia, PVLDB 2020 (2004.00827). Meets a precision or recall target with probability 1−δ under an oracle budget, using importance sampling on proxy scores.
- **ABae.** Kang, Guibas, Bailis, Hashimoto, Sun, Zaharia, PVLDB 2021 (2108.06313). Stratifies by proxy score, takes a pilot sample, then allocates near-optimally for aggregates with expensive predicates. Converges at the optimal rate.
- **TASTI.** Kang et al., SIGMOD 2022 (2009.04540). A single learned semantic index produces proxy scores for many queries. It is the closest analogue to Judgment's evals-as-indexes.
- **InQuest.** Russo, Hashimoto, Kang, Sun, Zaharia, PVLDB 16(11) 2023 (2308.09157). Streaming aggregates with proxies, dynamic re-stratification, and an oracle budget per segment. Error falls as 1/budget on *stationary* streams.
- **OASIS.** Marchant & Rubinstein, PVLDB 2017. Adaptive importance sampling for estimating F-measure.
- **LLM semantic operators.**
  - LOTUS (Patel et al., PVLDB 18(11) 2025, 2407.11418): guarantees relative to a "gold" plan, via SUPG-style two-threshold cascades.
  - BARGAIN (Zeighami, Shankar, Parameswaran, SIGMOD 2026, 2509.02896): accuracy, precision or recall targets, beating SUPG. FDJ (2512.05399) handles joins with guarantees.
  - Streaming cascades for semantic SQL (Liskowski & Schmaus, 2604.00660): joint precision and recall guarantees during streaming execution.
  - **ACTIS** (Marchant, Borovica-Gajic, Rubinstein, Ohrimenko, 2611.35595): finds state-of-the-art cascade tuners "certified unsound on up to 90.5% of benchmarks". Fixes this with incremental anytime-valid labeling and a value-of-information stopping rule.
  - Palimpzest, Abacus (PVLDB 19(5) 2026) and UQE (NeurIPS 2024) optimize cost and quality, but their abstracts claim no formal guarantees.

*Key mismatch:* every guarantee here is relative to the oracle model. In Judgment's stack, the oracle is the agent judge, not human truth.

## 4. Correcting for measurement error and misclassification

- **Prevalence correction.**
  - Rogan & Gladen (Am J Epidemiol 1978): θ = (p + Sp − 1)/(Se + Sp − 1).
  - Quantification literature: adjusted and probabilistic classify-and-count (Forman 2008), EM under prior shift (Saerens et al. 2002), BBSE (Lipton, Wang, Smola, ICML 2018).
  - Versions for LLM judges: Lee et al. (2511.21140, ICML 2026) build confidence intervals that propagate uncertainty from both the test set and the calibration set, and allocate calibration labels adaptively.
  - "Catching One in Five" (Zhang, Wang, Lei, 2606.10315), on a production ordering agent: the judge caught fewer than a quarter of human-confirmed systematic defects. Rogan–Gladen implies a 3–6× undercount and fails when the apparent rate is zero.
- **Regression with misclassified covariates.**
  - Classical tools: regression calibration and SIMEX (Carroll et al. 2006; Cook & Stefanski 1994).
  - ML predictions as covariates (Fong & Tyler, Political Analysis 2021).
  - Likelihood correction with validation data (TeBlunthuis, Hase, Chan, Communication Methods and Measures 2024).
  - DSL (Egami, Hinck, Stewart, Wei, NeurIPS 2023), which stays valid with arbitrarily biased surrogates if the gold-sampling probabilities are known.
  - LLM-hacking study (Baumann et al., 2509.08825 [snippet]): false-discovery and false-non-discovery rates surge near p = 0.05 when p-values come from LLM annotations.
- **How this relates to PPI.**
  - PPI is AIPW (Robins, Rotnitzky, Zhao 1994) or the two-phase difference estimator (Chen & Chen 2000; model-assisted survey sampling, Särndal et al. 1992; Breidt & Opsomer 2017), with known sampling probabilities and a fixed predictor.
  - The distinction that matters for monitoring is which invariance each method assumes:
    - Rogan–Gladen and classify-and-count assume P(judge | truth) is invariant (label shift). One calibration set can then serve every future window.
    - Calibration-style estimators assume P(truth | judge) is invariant.
    - PPI assumes neither, but needs fresh gold labels from each target window.
  - "Frozen Judges" is evidence that the Rogan–Gladen invariance fails across agent versions.

## 5. Change detection, confidence sequences, and e-processes

- **Foundations.** Howard, Ramdas, McAuliffe, Sekhon (Annals of Statistics 2021); betting confidence sequences (Waudby-Smith & Ramdas, JRSSB 2024); the safe anytime-valid inference review (Ramdas et al., Statistical Science 2023).
- **Change detection.** E-detectors (Shin, Ramdas, Rinaldo, NEJSDS 2023, 2203.03532); reduction of change detection to confidence sequences (Shekhar & Ramdas, ICML 2024, 2309.09111); conformal test martingales (Vovk et al. 2021). Label-shift changepoints from classifier scores (Evans & G'Sell, 2009.08592) is not anytime-valid and ignores uncertainty in the classifier's error rates.
- **Model monitoring.**
  - Podkopaev & Ramdas (ICLR 2022): a sequential test for harmful increases in risk, using labels.
  - Amoukou et al. (NeurIPS 2024, 2412.12910): the same without labels, using a learned error estimator as a proxy.
  - **PPRM [full]** (Zhang, Cai, Yu, Simeone, ICML 2026, 2602.02229): a PPI estimate minus an empirical-Bernstein confidence-sequence width gives an anytime-valid lower bound on *running* risk. Allows arbitrary nonstationarity, but needs at least one label per step and handles one predictor and one loss.
- **Who Drifted [full].** Y. Li, 2606.15474 (single-author preprint).
  - Setup: a cheap judge scores every item. A strong judge is sampled at a fixed rate or escalated by evidence. The *current* strong judge also re-scores a fixed set of human-labeled anchors.
  - Tests: prediction-powered e-values per rubric × stratum (Bonferroni-corrected) detect system drift. A betting e-process on the judge–human gap detects judge drift. A guard window decides which one to blame.
  - Comparison: a rolling z-test raised false alarms on 75% of drift-free streams.
  - Stated limits: it does not estimate prevalence, treats data as flat with no hierarchy, pools anchors across topics, makes no optimality claim, and tests one direction only.
- **Multiplicity.**
  - e-BH (Wang & Ramdas, JRSSB 2022) and online FDR with e-values (Xu & Ramdas, AISTATS 2024).
  - **Active multiple testing with proxy p- and e-values** (Xu, Wang, Wasserman, Roeder, Ramdas, 2502.05715): queries the expensive statistic with a probability that depends on the proxy, with FDR control.
- **Auditing with confidence sequences.** ATLAS (Lin et al., 2610.33262) chooses audits based on the task, with confidence-sequence guarantees. Hsu & Shekhar (2607.17409) build sequential evaluation confidence sequences with adaptive querying.

## GAPS

Each gap below says what I **could not find**; none of them is a claim that the work does not exist. Novelty risk is the chance that it has already been done, or soon will be.

**G1. Anytime-valid, cost-optimal multi-tier PPI with predictable escalation.**
- *Gap:* confidence sequences or e-processes for prevalence using three or more nested tiers: System One on everything, the agent judge on an adaptive subset, humans on a smaller subset. The allocation would be online, with a regret or optimality guarantee.
- *Closest:* MultiPPI and Active MultiPPI (asymptotic, not sequential). Kilian et al., prediction-powered e-values, PPRM and AAELI (one predictor each). Who Drifted (three tiers, but the strong judge is truth and humans only re-score anchors).
- **Risk: HIGH.** Several groups are one step away. Active prediction-powered e-values already mixes two e-values with a bandit.

**G2. Multi-resolution, hierarchical PPI (sessions > traces > spans).**
- *Gap:* PPI where proxies and gold labels sit at *different* levels, such as span-level System One, trace-level agent judge, and session-level human or outcome. Estimands would be nonlinear aggregates across levels, such as "any missed escalation in the session". Labels would be allocated by a multi-stage design (which sessions, then which traces within them), ideally with anytime validity.
- *Closest:* Cluster-robust PPI++ (one level, fixed design, asymptotic), Predict-then-Debias for clustered designs, and classical two-stage survey sampling. "Catching One in Five" notes that sensitivity must be measured at the same granularity as the prevalence.
- **Risk: MEDIUM-LOW.**

**G3. Online multi-behavior alerting with FDR control and a shared label budget.**
- *Gap:* for K behaviors × S slices, run prediction-powered e-detectors per cell and control online FDR over alarms (e-BH or e-LOND). Allocate the scarce agent-judge and human labels across cells by value of information.
- *Closest:* Who Drifted (Bonferroni, no allocation across cells), active multiple testing (offline), multi-task PPI (estimation only).
- **Risk: MEDIUM.**

**G4. Drift in judge error: when to reuse old gold labels.**
- *Gap:* a sequential test that checks whether the judge's error on *current* traffic is stable after an agent deploy. It would switch between label-shift-invariant correction (reusing the Rogan–Gladen or classify-and-count calibration) and fresh-label PPI, with anytime-valid coverage. A related option is down-weighting old labels with a guarantee under bounded drift.
- *Closest:* Who Drifted's fixed anchors detect a change *of the judge*, but cannot see judge error that depends on the agent version on new behaviors. "Frozen Judges" documents the problem. PPRM covers running averages, not the current window. R-AutoEval+ and Lee–Ma–Zhao are static.
- **Risk: MEDIUM.**

**G5. One cascade serving both item-level and population-level guarantees.**
- *Gap:* using the same selective-judge cascade and calibration labels (Trust or Escalate, SCOPE, Conformal Cascade) to also give valid prevalence intervals. That means correcting for selection by abstention, for example with known escalation probabilities plus PPI. It would also mean keeping per-item guarantees valid under drift. Active risk-controlling prediction sets do this only for prediction sets.
- **Risk: MEDIUM.**

**G6. Search guarantees relative to human truth through a noisy oracle.**
- *Gap:* precision or recall guarantees for proxy → agent-judge oracle → human-audit pipelines, and for composite, cross-granularity queries such as "sessions where A precedes B". SUPG, LOTUS, BARGAIN, SUPG-IT and ACTIS all certify against the oracle, and ACTIS shows that even oracle-relative tuning is often unsound.
- **Risk: MEDIUM-LOW.**

**G7. Error bars for ad hoc SQL over judge-produced label columns ("evals-as-indexes with error bars").**
- *Gap:* debiased GROUP BY and filter aggregates with valid, simultaneous intervals over user-chosen slices that have few gold labels each. This needs borrowing strength across slices (small-area estimation or cross-slice recalibration) and accounting for slices picked after seeing the data.
- *Closest:* ABae and InQuest compute predicates at query time. LACE (Zhang et al., 2608.16210) estimates per-condition performance with local control variates. Multi-task PPI.
- **Risk: MEDIUM-LOW**, held with less confidence because of the search outage.

**G8. Screening which behaviors matter.**
- *Gap:* prediction-powered association screening with FDR control (for example, prediction-powered knockoffs) across hundreds of noisy, session-clustered behavior labels against outcomes.
- **Risk: UNKNOWN.** I did not search this directly.

**Ranking by promise** (relevance × feasibility × 1/risk): G2 > G3 > G4 > G5+G6 combined > G7. G1 is the most natural fit for Judgment but the most crowded. A defensible contribution there would need G2 or G4 built in.
