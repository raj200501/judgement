# Citations added after the novelty checks

Three arXiv ids in REPORT.md §10 were added after the novelty notes were written, so no note recorded them. Wave 4 of
the claims audit flagged them as untraceable. Each abstract page was fetched on 2026-12-23 and matches the paper cited.

| id | Title | Authors | Submitted | Cited for | From the abstract |
|---|---|---|---|---|---|
| 2610.28886 | SANE: Automated Scorer-Specific Metamorphic Testing for LLM Judges | Ethan Ludwick, Yu-Chung Hsiao | 20 Oct 2026 (v2 23 Oct 2026) | metamorphic testing of LLM judges is established (§10, item a) | "SANE produces 3.7 times as many validated test families as the Judge Reliability Harness (JRH) at comparable end-to-end validity" (part of a longer sentence) |
| 2305.04388 | Language Models Don't Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting | Miles Turpin, Julian Michael, Ethan Perez, Samuel R. Bowman | 7 May 2023 (v2 9 Dec 2023) | a cue can move an answer without appearing in the explanation (§10, Exp 9d) | "However, we find that CoT explanations can systematically misrepresent the true reason for a model's prediction." |
| 2505.05410 | Reasoning Models Don't Always Say What They Think | Yanda Chen, Joe Benton, Ansh Radhakrishnan, et al. | 8 May 2025 | the same for reasoning models (§10, Exp 9d) | "CoTs reveal their usage of hints in at least 1% of examples where they use the hint, but the reveal rate is often below 20%" (part of a longer sentence) |

2610.28886 was added in the release audit (commit 58258ac); 2305.04388 and 2505.05410 were added with the Exp 9d
write-up, after the third novelty check (novelty_exp9.md) had finished.
