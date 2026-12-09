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
