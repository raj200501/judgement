from collections import defaultdict
from dataclasses import dataclass
from typing import List, Dict, Hashable, Tuple

@dataclass
class TwinPair:
    group: Hashable
    success: int    # index into the input list
    failure: int
    k: int          # length of the identical shared prefix

@dataclass
class BranchNode:
    group: Hashable
    depth: int                      # number of shared steps before the branch
    children: Dict[Tuple, List[int]]  # next-step key -> indices of trajectories taking it

def _shared(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n

def find_twins(trajs, min_shared=3, disjoint=True):
    """Pairs (success, failure) in the same group sharing >= min_shared identical steps, then diverging
    (k < both lengths). With disjoint=True each trajectory is used at most once, longest prefixes first."""
    by = defaultdict(list)
    for i, t in enumerate(trajs):
        by[t.group].append(i)
    out = []
    for g, idx in by.items():
        keys = {i: [s.key() for s in trajs[i].steps] for i in idx}
        S = [i for i in idx if trajs[i].outcome > 0]
        F = [i for i in idx if trajs[i].outcome <= 0]
        cand = []
        for i in S:
            for j in F:
                k = _shared(keys[i], keys[j])
                if k >= min_shared and k < min(len(keys[i]), len(keys[j])):
                    cand.append((k, i, j))
        used = set()
        for k, i, j in sorted(cand, reverse=True):
            if disjoint and (i in used or j in used):
                continue
            used.update([i, j])
            out.append(TwinPair(g, i, j, k))
    return out

def branch_nodes(trajs, max_depth=12, min_children=2):
    """All prefix-trie nodes (per group) where >= min_children distinct next steps are taken.
    Includes nodes regardless of outcomes (selecting on outcome variation biases effect estimates)."""
    by = defaultdict(list)
    for i, t in enumerate(trajs):
        by[t.group].append(i)
    nodes = []
    for g, idx in by.items():
        keys = {i: [s.key() for s in trajs[i].steps] for i in idx}
        frontier = {(): idx}
        for d in range(max_depth):
            nxt = {}
            for pref, members in frontier.items():
                ch = defaultdict(list)
                for i in members:
                    if len(keys[i]) > d:
                        ch[keys[i][d]].append(i)
                if len(ch) >= min_children:
                    nodes.append(BranchNode(g, d, dict(ch)))
                for k, v in ch.items():
                    if len(v) >= 2:
                        nxt[pref + (k,)] = v
            frontier = nxt
            if not frontier:
                break
    return nodes

@dataclass
class SamePair:
    group: Hashable
    a: int          # index into the input list
    b: int
    k: int          # length of the identical shared prefix
    outcome: float  # the shared outcome class (outcome of run a)

def find_same_outcome_twins(trajs, min_shared=3, disjoint=True, exclude=()):
    """Same-outcome twins, the A/A placebo for the twin audit: pairs in the same group with the same outcome (both
    > 0 or both <= 0) sharing >= min_shared identical steps, then diverging (k < both lengths). Same greedy rule as
    find_twins (longest prefixes first, each run used at most once with disjoint=True). Runs whose index is in
    `exclude` (e.g. the members of opposite-outcome pairs) and runs with a NaN outcome are skipped."""
    excl = set(exclude)
    by = defaultdict(list)
    for i, t in enumerate(trajs):
        if i not in excl and t.outcome == t.outcome:
            by[t.group].append(i)
    out = []
    for g, idx in by.items():
        keys = {i: [s.key() for s in trajs[i].steps] for i in idx}
        for success in (True, False):
            members = [i for i in idx if (trajs[i].outcome > 0) == success]
            cand = []
            for x in range(len(members)):
                for z in range(x + 1, len(members)):
                    i, j = members[x], members[z]
                    k = _shared(keys[i], keys[j])
                    if k >= min_shared and k < min(len(keys[i]), len(keys[j])):
                        cand.append((k, i, j))
            used = set()
            for k, i, j in sorted(cand, reverse=True):
                if disjoint and (i in used or j in used):
                    continue
                used.update([i, j])
                out.append(SamePair(g, i, j, k, float(trajs[i].outcome)))
    return out

def splice_text(target, donor, k):
    """Copy of `target` whose first k steps carry the donor's narration (Step.thought) and timestamps (Step.t). Twins
    share actions and observations in steps 1..k but not their sampled narration or their clock times; giving both the
    donor's makes steps 1..k byte-identical, so any label difference about steps 1..k comes from the rest of the run
    (REPORT section 2)."""
    from dataclasses import replace
    from .trajectory import Trajectory
    steps = [replace(s, thought=donor.steps[i].thought, t=donor.steps[i].t) if i < k and i < len(donor.steps) else s
             for i, s in enumerate(target.steps)]
    return Trajectory(id=target.id, group=target.group, steps=steps, outcome=target.outcome, meta=dict(target.meta))
