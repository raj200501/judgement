# Exp 5 results: branch-point natural experiments on a second, stronger agent

Pre-registration: `PREREG.md`, committed before any outcome in this dataset was examined.

| Item | Value |
|---|---|
| Code | `extract.py` (streams the 2 GB parquet), `analyze.py` |
| Full output | `results/summary.md` |
| Agent A | Qwen3-Coder-480B-A35B + OpenHands 0.54 (nebius/SWE-rebench-openhands-trajectories): 67,074 runs, 6,306 tasks, resolve rate 0.479, temperature 0.7 / top_p 0.8 per the released config |
| Agent B (re-analysed with the same class-grouped node definition) | Llama-3.1-70B SWE-agent |

## TL;DR
1. **R1 is untestable, i.e. underpowered as pre-registered.** The reproduce-first reversal cannot be tested on the strong agent.
   - Not for lack of data: its policy almost never puts `create_repro` and `search` up as sibling choices after an identical history.
   - Exact-history definition: 0 nodes. Action+observation definition: 1 node, against 394 for Llama.
2. **Where the strong agent does branch after a byte-identical history, the choice does not matter.**
   - Its only exact-history decision is the first step: `think` first vs look at the repo first. That is 938 tasks, and the
     think branch takes 53% of sibling runs.
   - Effect: **−0.1 pp [−0.9, +0.8]**, a precise null under clean identification. The history is the identical prompt and
     the choice is made by sampling alone.
3. **All 11 OpenHands contrasts with at least 30 nodes are within ±4 pp.** Most CIs include 0.
   - Joint class effects do not transfer out of sample: held-out slope **0.07 (SE 0.30)**.
   - For Llama with the identical method: slope **0.90 (SE 0.12)**, and create_repro − search = **−4.4 pp [−6.2, −2.8]**
     (394 nodes). Llama still picks create_repro at 52% of those nodes.
4. **Dashboards still report large "drivers" for the strong agent.**
   - Within-task "ever ran tests" vs success: **+9.2 pp**. At the agent's actual decision points, choosing to run tests:
     **−1.0 pp**.
   - Spearman between natural-experiment and within-task dashboard class rankings: **−0.50** for OpenHands (3 classes; most
     classes occur in every run, so they cannot be ranked) and +0.61 for Llama.
   - For Llama, the dashboard sign is reversed for the key behavior: create_repro "ever" +1.0 pp vs natural experiment
     −4.3 pp.

## Interpretation (stated as a hypothesis, not a pre-registered finding)
- A well-trained stochastic policy should randomize mostly between actions of near-equal value. For an entropy-regularized
  optimal policy, pi(a|s) is proportional to exp(Q(s,a)/tau), so two frequently sampled siblings have similar Q.
- Branch-point natural experiments therefore measure **policy calibration at the agent's own decision points**:
  - A significant branch effect is a free, label-free estimate of advantage, A(s,a) - A(s,b). It means the policy samples
    a worse action too often, as Llama does with create_repro (52% of siblings, −4.4 pp).
  - A precise null, as for Qwen3-Coder at its first step, says that local choice is already calibrated.
- This is the policy-improvement reading of the same estimator that RL papers use on-policy (TEMPO/GiGPO). Here it costs
  nothing, because it is read off production logs.
- It is also a warning. Free experiments are only as rich as the agent's uncertainty. Strong agents branch rarely after
  identical histories, because their reasoning text diverges at the first step. So the yardstick covers few decisions, and
  a vendor needs volume per task (here ~10 runs per task) to get any.

## Pre-registered hypotheses
| | Result |
|---|---|
| R1 create_repro − search < 0 | **Underpowered** (0 exact-history nodes, 1 action+observation node). Not failed. |
| R2 sign agreement | 1/3 contrasts share a sign. All three are near-null in both agents: navigate−search −0.3 vs +0.0; navigate−shell_inspect −2.2 vs +0.5; search−shell_inspect +0.6 vs +2.2 [+0.0, +4.5]. |
| R3 mechanism (iteration-limit exits, steps) | Not estimable for R1's contrast (1 node). |
| R4 held-out calibration | OpenHands slope 0.07 (SE 0.30) with ao keys, −0.19 (SE 0.89) with exact keys, so there is no transferable signal. Llama 0.90 (SE 0.12). |
| R5 naive dashboard vs natural experiments | OpenHands Spearman −0.50 (3 classes). Llama +0.61 (7 classes), but the dashboard has the wrong sign for create_repro, edit and other, and overstates navigate (+7.1 vs +0.2 pp). |

## Deviations
1. **The `think` tool in the action+observation key.** In `ao` keys its argument is treated as thought text and ignored. It
   is reasoning, not an action on the environment, and its observation is a constant. This is the pre-registered
   "thoughts ignored" definition made concrete; it is documented in `extract.py`.
2. **R2's first version used a fixed list of contrasts.** It was replaced by all top-2 class pairs with at least 30 nodes in
   both agents, which is what the pre-registration specifies. Both runs printed the same three shared contrasts.
3. **Contexts.** 19 tasks have two distinct prompt hashes and are kept as separate contexts, as pre-registered.

## Caveats
- One strong agent, one scaffold, Python repos only.
- The action classes are coarse and bundle the reasoning text with the command.
- At depth > 0 the `ao` definition ignores earlier thoughts, which differ between siblings. Only the depth-0 exact-history
  result is free of that possible confounder.
