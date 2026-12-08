"""0/1 Knapsack Blitz: Fastest Solver Wins entry.

Solves a batch of exact 0/1 knapsack cases. The program reads the batch
from /input/<id>.in (the only file in /input) and writes one maximum total
value per case, in order, to /output/<id>.out. Standard input is closed
and standard output is not read.

Method, picked per case (every case meets at least one of the four bounds
the rules guarantee, so the picked method is always fast and exact):

1. Drop items that can never help: weight > W, or value 0 (taking one
   never raises the total).
2. If every usable item fits (total weight <= W), the answer is the sum
   of their values.
3. n <= 30 usable items: meet in the middle — enumerate both halves,
   prune each half to its nondominated (weight, value) pairs, and
   binary-search the best partner for each left subset.
4. Otherwise: a sparse Pareto-frontier DP. States are the nondominated
   (weight, value) pairs, sorted by weight with strictly increasing
   value and only the best value kept at each weight. Items are taken
   lightest first, which keeps the frontier compact early. Each item
   extends the frontier and merges it back, pruning dominated states.
   The frontier holds at most min(W, total value) + 1 states, so the
   work per case is bounded by n * min(W, total value) — inside the
   2,000,000-cell bounds the rules guarantee — while on ordinary random
   data the frontier stays far smaller than W, which is what makes this
   faster than a dense DP over capacities or values.

Pure Python standard library only (bisect, os, sys). No network, no
imports beyond the standard library, no files read besides the input.
"""

import os
import sys
from bisect import bisect_right


def _prune(pairs):
    """Nondominated (weight, value) pairs, sorted by weight.

    Pairs are sorted by weight ascending, value descending (stored as
    (weight, -value) so a plain sort does it), and a pair survives only
    when its value beats every lighter-or-equal pair seen so far. For
    equal weights only the best value survives: a lighter-or-equal pair
    worth at least as much dominates the rest, so for any fixed partner
    (meet in the middle) or any continuation (frontier DP) the
    dominating pair is always at least as good.
    """
    ordered = sorted((w, -v) for w, v in pairs)
    weights = []
    values = []
    best = 1  # -value is <= 0, so the (0, 0) pair always passes
    for w, nv in ordered:
        if nv < best:
            weights.append(w)
            values.append(-nv)
            best = nv
    return weights, values


def _subsets(items, W):
    """All (weight, value) subset sums of items, each subset within W."""
    res = [(0, 0)]
    for wi, vi in items:
        res += [(w + wi, v + vi) for w, v in res if w + wi <= W]
    return res


def _meet_in_middle(items, W):
    """Exact solver for n <= 30 usable items."""
    half = len(items) // 2
    # Prune both halves to their nondominated pairs: a dominated left
    # subset can never beat the pair that dominates it, since the
    # dominating subset leaves at least as much room for the partner.
    lw, lv = _prune(_subsets(items[:half], W))
    rw, rv = _prune(_subsets(items[half:], W))
    ans = 0
    for w, v in zip(lw, lv):
        i = bisect_right(rw, W - w) - 1
        if i >= 0:
            tot = v + rv[i]
            if tot > ans:
                ans = tot
    return ans


def _frontier_dp(items, W):
    """Exact sparse DP over nondominated (weight, value) states.

    States are stored as (weight, -value) so a plain sort orders them by
    weight ascending, best value first within a weight. The scan keeps a
    state only when its value beats every lighter-or-equal state seen so
    far, which drops every dominated pair — including all but the best
    value at each weight, which is what keeps the frontier at most
    min(W, total value) + 1 states instead of growing with the number
    of subsets that share a weight.
    """
    states = [(0, 0)]
    # Lightest first: early states stay light, so the frontier grows
    # gradually instead of jumping to near W on the first heavy item.
    for wi, vi in sorted(items):
        new = [(w + wi, nv - vi) for w, nv in states if w + wi <= W]
        if not new:
            continue
        # states and new are each sorted by (weight, -value); Timsort
        # merges the two runs in linear time.
        merged = sorted(states + new)
        pruned = []
        best = 1  # -value is <= 0, so the (0, 0) state always passes
        append = pruned.append
        for w, nv in merged:
            if nv < best:
                append((w, nv))
                best = nv
        states = pruned
    return -states[-1][1]


def solve_case(items, W):
    """Maximum total value of a subset of items with total weight <= W."""
    usable = [(w, v) for w, v in items if w <= W and v > 0]
    if not usable:
        return 0
    total_w = 0
    total_v = 0
    for w, v in usable:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v
    if len(usable) <= 30:
        return _meet_in_middle(usable, W)
    return _frontier_dp(usable, W)


def solve_all(data):
    """Parse the whole batch (list of ints) and return answer lines."""
    it = iter(data)
    t = next(it)
    out = []
    for _ in range(t):
        n = next(it)
        W = next(it)
        items = [(next(it), next(it)) for _ in range(n)]
        out.append(str(solve_case(items, W)))
    return out


def main():
    if len(sys.argv) >= 3:
        # Local testing only: main.py <input file> <output file>.
        in_path, out_path = sys.argv[1], sys.argv[2]
    else:
        in_files = [n for n in os.listdir("/input") if n.endswith(".in")]
        if len(in_files) != 1:
            raise ValueError(f"expected exactly one .in file in /input, got {in_files}")
        in_path = os.path.join("/input", in_files[0])
        os.makedirs("/output", exist_ok=True)
        out_path = os.path.join("/output", in_files[0][:-3] + ".out")
    with open(in_path, "rb") as f:
        data = list(map(int, f.read().split()))
    answers = solve_all(data)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(answers))
        f.write("\n")


if __name__ == "__main__":
    main()
