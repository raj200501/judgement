# R3: Statistically valid inference and search with noisy LLM judges (literature as of 2026-12-09)

**Provenance.** Most details come from arXiv abstract pages or proceedings pages. **[full]** marks papers whose full text I read in part. **[snippet]** marks items I know only from search snippets. Many 2026 items are recent and sometimes single-author preprints, so their claims are unreplicated. The web-search budget that all agents share ran out mid-review. After that, I checked IDs by fetching arXiv abstracts directly. I could not run the planned searches on PPI with knockoffs or with small-area estimation, so the "could not find" claims in G7 and G8 rest on less searching than the others.

**Judgment's setup in this literature's terms.**
- *Labelers:* T0 is a System One model that runs on every span or trace. T1 is an agent judge, run on a sample or on escalated cases. T2 is a human or customer label, which is rare.
- *Targets:* prevalence of behavior *b* in slice *s* during window *t*; alarms when that prevalence moves; behavior-indexed search results; and associations between behaviors and outcomes.
- *Common structure:* almost everything below is a two-phase-sampling difference/AIPW estimator. It takes the proxy's mean over all items, then adds the mean of (gold − proxy) over a probability sample.
- *How methods differ:* what is adaptive, whether validity holds at every time point ("anytime-valid"), and whether the guarantee is relative to humans or to an oracle model.

## 1. The prediction-powered inference (PPI) family

- **PPI.** Angelopoulos, Bates, Fannjiang, Jordan, Zrnic, *Science* 2023 (arXiv 2301.09633). Valid confidence intervals for convex M-estimands (means, quantiles, GLM coefficients) from *n* gold labels plus *N* predictions, whatever the predictor. Handles covariate shift with known weights, and label shift for a restricted class of estimands. *Relevance:* the baseline for "prevalence with error bars". The gold labels must come from the distribution being estimated.
- **PPI++.** Angelopoulos, Duchi, Zrnic 2023 (2311.01453). A power-tuning weight λ makes it asymptotically never worse than gold labels alone, so a bad System One judge is automatically down-weighted.
- **Cross-PPI.** Zrnic & Candès, *PNAS* 2024 (2309.16598). Fits the predictor by cross-fitting on the same labels used for debiasing.
- **Other variants.** PPBoot (Zrnic 2024, 2405.18379). Recalibrated PPI (Ji, Lei, Zrnic, 2501.09731) learns an optimal imputed loss and connects PPI to the surrogate-outcome literature.
- **Stratified PPI.** Fisch, Maynez, Hofer, Dhingra, Globerson, Cohen, NeurIPS 2024 (2406.04291). Sets λ and the label allocation per stratum. Gains are large when judge quality varies by stratum, for example by trace length, task type, customer, or judge confidence.
- **Active statistical inference.** Zrnic & Candès, ICML 2024 (2403.03208). Labels each item with probability proportional to model uncertainty, then inverse-weights. Validity is asymptotic, including when the model is updated batch by batch.
- **Confidence-driven inference.** Gligorić, Zrnic, Lee, Candès, Jurafsky, NAACL 2025 (2408.15204). Uses the LLM's own stated confidence to choose which items go to humans, needing more than 25% fewer human labels. *Relevance:* a direct template for escalating uncertain traces.
- **Evaluation and ranking.**
  - AutoEval Done Right (Boyeau, Angelopoulos, Li, Yosef, Malik, Jordan, ICML 2025, 2403.07008) applies PPI to model evaluation and Bradley–Terry rankings.
  - Prediction-Powered Ranking (Chatzi, Straitouri, Thejaswi, Gomez-Rodriguez, NeurIPS 2024, 2402.17826) gives sets of possible rank positions with simultaneous coverage, so "which failure matters most" can be answered as a set. Extensions cover adaptively collected human feedback (Sargent et al., 2611.13186) and ranking metrics (Divekar, 2606.05308).
  - Applied precedents: ARES (Saad-Falcon et al., NAACL 2024) and win-rate estimation from synthetic feedback (Zhou, Song, Zanette, 2502.10563).
- **Priors.** Bayesian PPI (Hofer et al., 2405.06034) and FAB-PPI (Cortinovis & Caron, 2502.02363). FAB-PPI keeps frequentist validity while a prior on judge quality, for example from judge-alignment history, tightens intervals.
- **Multiple predictors with different costs.**
  - **MultiPPI [full].** Cowen-Breen, Agarwal, Bates, Cohen, Eisenstein, Globerson, Fisch, 2603.27414 (ICLR 2026).
    - Estimator: a weighted sum of means over predictor subsets.
    - Allocation: solved as a cone or semidefinite program under arbitrary, non-additive costs. A cascade of cheaper raters debiasing more expensive ones is a special case.
    - Guarantees: minimax optimal and asymptotically normal.
    - Limits: i.i.d. data, means only, allocation fixed in advance, and covariance estimated from about 250 fully labeled items. No treatment of sequential, clustered, or shifted data.
  - **Active MultiPPI.** Brawand et al., 2605.08429. Routes each item to a subset of predictors and samples gold labels by residual uncertainty. Validity is asymptotic.
  - **Cost-optimal active evaluation.** Angelopoulos, Eisenstein, Berant, Agarwal, Fisch, 2506.07949. Splits a budget between a weak rater and a strong rater.
  - *Relevance:* for means, the static System One → agent judge → human problem is now largely solved.
- **Anytime-valid PPI and e-values.**
  - Kilian, Cortinovis, Caron, NeurIPS 2025 (2505.18000): prediction-powered confidence sequences on i.i.d. streams, valid at every time point asymptotically.
  - Csillag, Struchiner, Goedert, ICML 2025 (2502.04294): every e-value procedure has a prediction-powered counterpart, which is anytime-valid when built from e-processes. Follow-ups give an offline conformal version (2510.16166) and an active, bandit-mixed version (NeurIPS 2026 listing [snippet]).
  - R-AutoEval+ (Park, Zecchin, Simeone, NeurIPS 2025, 2505.18659): finite-sample reliability guarantees, with reliance on the autoevaluator that adapts to its accuracy.
  - AAELI (Gao, Hu, Liu, Zhou, 2611.15197): exactly anytime-valid empirical-likelihood confidence sequences with adaptive human auditing.
- **Regression and covariates.**
  - Predict-then-Debias (Kluger, Lu, Zrnic, Wang, Bates, 2501.18577) handles imputed covariates and weighted, stratified, or clustered gold samples.
  - Generalized PPI (Zou, Witten, Williamson, 2602.10332) extends to any regular asymptotically linear estimator, including TPR, FPR and AUC, and to covariate shifts.
  - Earlier post-prediction inference: Wang–McCormick–Leek (PNAS 2020), with a critique by Motwani & Witten (JMLR 2023), and PSPA (Miao et al., 2311.14220).
  - *Relevance:* tests such as "does behavior *b* predict churn?" when the behavior label comes from a judge.
- **Distribution shift.** Label-shift-efficient inference (Lee, Ma, Zhao, JMLR 2026, 2508.17780). The conformal PPI paper (2510.16166) claims validity under continuous shift.
- **Clustered data.** **Cluster-robust PPI++** (Broska & Howes, 2610.09601, Oct 2026). Closed-form standard errors and partially labeled clusters. In their application, plain PPI++ covered less than 60% of the time. It handles one level of clustering, is asymptotic, and uses a fixed design.
- **Many tasks.** Multi-task PPI (Emmenegger, Stahler, Podimata, 2605.29249) recalibrates the proxy across tasks; asymptotically, gains beyond PPI++ require a nonlinear proxy-to-truth relationship. evalstats (Arawjo, 2609.35815) provides PPI versions of common tests, with guidance on family-wise error.
- **Limits and evidence of failure.**
  - Dorner, Nastl, Hardt, ICLR 2025 (2410.13341): if the judge is no more accurate than the model being evaluated, no debiasing method cuts the gold labels needed by more than half.
  - Fiedler (2605.06939): sharing one calibration across the models being compared can reverse the comparison.
  - J. Li, "Frozen Judges, Moving Agents" (2609.34198): judge error depends on the agent version. Carrying over the old version's calibration raised comparison error from 3.8 to 19.5 points.
  - *Implication:* savings are roughly a factor of 1/(1−ρ²), where ρ is the correlation between judge and truth. Rare behaviors with low judge sensitivity benefit little.

**Coverage of Judgment's requirements.** Columns: (a) multiple fidelities with costs; (b) sequential monitoring or drift; (c) hierarchical data; (d) many behaviors at once.

| Method | (a) | (b) | (c) | (d) |
|---|---|---|---|---|
| PPI, PPI++, Cross-PPI | one predictor | no | no | no multiplicity control |
| Stratified PPI | no | no | strata only | per stratum |
| Active inference, confidence-driven inference | one predictor plus label policy | batch, asymptotic | no | no |
| MultiPPI, Active MultiPPI, cost-optimal evaluation | **yes** (static or per item) | no | no | one target |
| Anytime-valid PPI, PP e-values, AAELI | no | **yes** | no | e-BH in principle |
| PPRM | no | **yes** (alarms) | no | one loss |
| Who Drifted | 3 tiers, strong judge treated as truth | **yes** | no | Bonferroni over cells |
| Cluster-robust PPI++, Predict-then-Debias | no | no | **one level** | no |
| Multi-task PPI | no | no | no | **yes** |

## 2. Selective evaluation and risk-controlled judges

- **Trust or Escalate.** Jung, Brahman, Choi, ICLR 2025 oral (2407.18370).
  - Guarantee: P(the judge agrees with humans, given it does not abstain) ≥ 1−α, with probability at least 1−δ.
  - Method: the abstention threshold is set by fixed-sequence testing on a calibration set. A "Simulated Annotators" confidence score improves coverage. The guarantee survives a cascade from cheap to strong judges.
- **SCOPE.** Badshah, Emami, Sajjad, ICML 2026 (2602.13110). Finite-sample control of the error rate among accepted pairwise verdicts.
- **Judge, Retrieve, or Abstain.** Same authors, COLM 2026 (2608.17994). Routes from parametric judging to retrieval with Clopper–Pearson error control.
- **Conformal Cascade.** Dou, Lian, Li, 2607.25018. Defers whenever the conformal prediction set holds more than one answer, giving coverage of at least 1−Kα.
- **Selection with FDR control.** Conformal selection (Jin & Candès, JMLR 2023) and Conformal Alignment (Gui, Jin, Ren, NeurIPS 2024). These are templates for "return traces with behavior X at false-discovery rate ≤ q".
- **Risk-control tools.** Learn-then-Test (2110.01052), conformal risk control (ICLR 2024), and active, anytime-valid risk-controlling prediction sets (Xu, Karampatziakis, Mineiro, NeurIPS 2024). The last is sequential, label-budgeted, and predictor-assisted.
- **Replacing annotators.** The Alt-Test (Calderon, Reichart, Dror, 2501.10970).

*Caveat:* these methods certify accepted items. Prevalence computed from accepted items is biased, because abstentions concentrate on hard traces. They also assume exchangeability, which drift breaks.

## 3. Approximate query processing with proxies, and LLM semantic operators

- **Early proxy systems.** NoScope (PVLDB 2017) and probabilistic predicates (Lu et al., SIGMOD 2018) give cheap filters. BlazeIt (PVLDB 2019) uses proxies as control variates for aggregates.
- **SUPG.** Kang, Gan, Bailis, Hashimoto, Zaharia, PVLDB 2020 (2004.00827). Meets a precision or recall target with probability 1−δ under an oracle budget, using importance sampling on proxy scores.
- **ABae.** Kang et al., PVLDB 2021 (2108.06313). Stratifies by proxy score and allocates samples near-optimally for aggregates with expensive predicates.
- **TASTI.** Kang et al., SIGMOD 2022 (2009.04540). One learned semantic index supplies proxy scores for many queries. It is the closest analogue to Judgment's evals-as-indexes.
- **InQuest.** Russo, Hashimoto, Kang, Sun, Zaharia, PVLDB 2023 (2308.09157). Streaming aggregates with dynamic strata and per-segment oracle budgets. Its error bounds assume *stationary* streams.
- **OASIS.** Marchant & Rubinstein, PVLDB 2017. Adaptive importance sampling for estimating F-measure.
- **LLM semantic operators.**
  - LOTUS (Patel et al., PVLDB 2025, 2407.11418): SUPG-style cascades with guarantees relative to a "gold" plan.
  - BARGAIN (Zeighami, Shankar, Parameswaran, SIGMOD 2026, 2509.02896) beats SUPG. FDJ (2512.05399) handles joins.
  - Streaming cascades for semantic SQL (Liskowski & Schmaus, 2604.00660).
  - **ACTIS** (Marchant, Borovica-Gajic, Rubinstein, Ohrimenko, 2611.35595): finds state-of-the-art cascade tuners "certified unsound on up to 90.5% of benchmarks". Proposes anytime-valid incremental labeling with a value-of-information stopping rule.
  - Abacus (PVLDB 2026) and UQE (NeurIPS 2024): their abstracts claim no formal guarantees.

*Key mismatch:* every guarantee here is relative to the oracle model. For Judgment, that oracle would be the agent judge, not human truth.

## 4. Correcting for measurement error and misclassification

- **Prevalence correction.**
  - Rogan & Gladen (1978): θ = (p + Sp − 1)/(Se + Sp − 1).
  - Quantification literature: adjusted classify-and-count (Forman 2008), EM under prior shift (Saerens et al. 2002), BBSE (Lipton et al., ICML 2018).
  - Lee et al. (2511.21140, ICML 2026): Rogan–Gladen intervals for LLM judges that propagate calibration uncertainty, plus adaptive calibration allocation.
  - "Catching One in Five" (Zhang, Wang, Lei, 2606.10315), on a production agent: the judge caught fewer than a quarter of human-confirmed defects. Rogan–Gladen implies a 3–6× undercount and fails when the apparent rate is zero.
- **Associations.**
  - Classical tools: regression calibration and SIMEX (Carroll et al. 2006; Cook & Stefanski 1994).
  - ML predictions as covariates (Fong & Tyler 2021).
  - Likelihood correction (TeBlunthuis, Hase, Chan 2024).
  - DSL (Egami et al., NeurIPS 2023): valid with arbitrarily biased surrogates if the gold-sampling probabilities are known.
  - LLM-hacking study (Baumann et al., 2509.08825 [snippet]): error rates surge near p = 0.05 when p-values come from LLM annotations.
- **How this relates to PPI.**
  - PPI is AIPW (Robins, Rotnitzky, Zhao 1994), equivalently the two-phase difference estimator (Chen & Chen 2000; Särndal et al. 1992; Breidt & Opsomer 2017), with known sampling probabilities and a fixed predictor.
  - The methods differ in which invariance they assume:
    - Rogan–Gladen and classify-and-count assume P(judge | truth) stays fixed (label shift), so one calibration set serves every future window.
    - Calibration estimators assume P(truth | judge) stays fixed.
    - PPI assumes neither, but needs fresh gold labels for each window.
  - "Frozen Judges" suggests the Rogan–Gladen invariance fails across agent versions.

## 5. Change detection and confidence sequences

- **Foundations.** Howard et al. (Annals of Statistics 2021); betting confidence sequences (Waudby-Smith & Ramdas, JRSSB 2024); e-detectors (Shin, Ramdas, Rinaldo, 2023); reduction of change detection to confidence sequences (Shekhar & Ramdas, ICML 2024); conformal test martingales (Vovk et al. 2021). Changepoint detection under label shift (Evans & G'Sell, 2009.08592) is not anytime-valid and ignores uncertainty in the classifier's error rates.
- **Model monitoring.**
  - Podkopaev & Ramdas (ICLR 2022) monitor risk using labels.
  - Amoukou et al. (NeurIPS 2024) work without labels, using a learned error estimator.
  - **PPRM [full]** (Zhang, Cai, Yu, Simeone, ICML 2026, 2602.02229): a PPI estimate minus an empirical-Bernstein confidence-sequence width gives an anytime-valid lower bound on *running* risk under arbitrary nonstationarity. Needs at least one label per step, one predictor, one loss.
- **Who Drifted [full].** Y. Li, 2606.15474.
  - Setup: a cheap judge scores every item. A strong judge is sampled, and periodically re-scores fixed human-labeled anchors.
  - Tests: prediction-powered e-values per rubric × stratum, with Bonferroni correction, detect system drift. A betting e-process on the judge–human gap detects judge drift. A guard window decides which to blame.
  - Comparison: rolling z-tests raised false alarms on 75% of drift-free streams.
  - Stated limits: no prevalence estimates, no hierarchy, no optimality claim, one direction only.
- **Multiplicity.** e-BH (Wang & Ramdas, JRSSB 2022) and online e-value FDR (Xu & Ramdas, AISTATS 2024). Active multiple testing with proxy p- and e-values (Xu, Wang, Wasserman, Roeder, Ramdas, 2502.05715) queries the expensive statistic with a probability that depends on the proxy, with FDR control.
- **Auditing.** ATLAS (2610.33262) audits labels with task-aware selection and confidence sequences. Hsu & Shekhar (2607.17409) build sequential evaluation confidence sequences.

## GAPS

Each gap says what I **could not find**; none is a claim that the work does not exist. Risk is the chance that it is already done or soon will be.

**G1. Anytime-valid, cost-optimal multi-tier PPI with escalation.**
- *Gap:* confidence sequences or e-processes for prevalence over three or more tiers: System One on everything, the agent judge on an adaptive subset, humans on a smaller one. Allocation would be online, with a regret guarantee.
- *Closest:* MultiPPI and Active MultiPPI are not sequential. Anytime-valid PPI, PP e-values, PPRM and AAELI use one predictor. Who Drifted treats the strong judge as truth.
- **Risk: HIGH.** The bandit-mixed PP e-values work is one step away.

**G2. Multi-resolution, hierarchical PPI (sessions > traces > spans).**
- *Gap:* proxies and gold labels at *different* levels, for example span-level System One, trace-level agent judge, and session-level human or outcome labels. Estimands would be nonlinear aggregates such as "any missed escalation in the session". Labels would be allocated in stages (which sessions, then which traces within them), ideally with anytime validity.
- *Closest:* Cluster-robust PPI++ (one level, fixed design), Predict-then-Debias for clustered designs, and two-stage survey sampling.
- **Risk: MEDIUM-LOW.**

**G3. Online multi-behavior alerting with FDR control and a shared label budget.**
- *Gap:* prediction-powered e-detectors for each behavior × slice cell, with online FDR control (e-BH or e-LOND), and judge and human labels allocated across cells by value of information.
- *Closest:* Who Drifted (Bonferroni, no allocation across cells), active multiple testing (offline), multi-task PPI (estimation only).
- **Risk: MEDIUM.**

**G4. Drift in judge error: when can old gold labels be reused?**
- *Gap:* a sequential test of whether the judge's error on *current* traffic is stable after an agent deploy. It would switch between label-shift-invariant correction (reusing a Rogan–Gladen calibration) and PPI on fresh labels, with anytime-valid coverage. Alternatively, a down-weighting scheme for old labels with a guarantee under bounded drift.
- *Closest:* Who Drifted's anchors detect a change *of the judge*, not judge error that depends on the agent version. "Frozen Judges" documents the problem. PPRM covers running averages only.
- **Risk: MEDIUM.**

**G5. One cascade serving both item-level and population-level guarantees.**
- *Gap:* using the calibration labels from Trust or Escalate, SCOPE, or Conformal Cascade to also produce valid prevalence intervals, correcting for selection by abstention through known escalation probabilities plus PPI. Per-item guarantees would also need to stay valid under drift.
- **Risk: MEDIUM.**

**G6. Search guarantees relative to human truth.**
- *Gap:* precision and recall guarantees for proxy → agent-judge oracle → human-audit pipelines, and for composite queries across granularities, such as "sessions where A precedes B". All the database methods in Section 3 certify against the oracle only.
- **Risk: MEDIUM-LOW.**

**G7. Error bars for ad hoc SQL over judge-produced label columns.**
- *Gap:* debiased GROUP BY aggregates with simultaneous intervals over user-chosen slices that have few gold labels each. This needs borrowing strength across slices and accounting for slices chosen after seeing the data.
- *Closest:* ABae, InQuest, LACE (local control variates, 2608.16210), multi-task PPI.
- **Risk: MEDIUM-LOW**, with lower confidence because of the search outage.

**G8. Screening which behaviors matter.**
- *Gap:* prediction-powered association screening with FDR control across hundreds of noisy, session-clustered behavior labels.
- **Risk: UNKNOWN.** I did not search this.

**Ranking by promise.** G2 > G3 > G4 > G5 and G6 together > G7. G1 fits Judgment's stack most naturally but is the most crowded area. A defensible contribution there would need G2 or G4 built in.
