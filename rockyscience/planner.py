"""Exact finite-design planning. Each report or sensor can be purchased once.

Each row is a possible world including nuisance variables and measurement noise.
The row weights encode a joint distribution. A posterior update keeps all worlds
consistent with the complete observation history. No independence assumption.
"""
from __future__ import annotations

from functools import lru_cache
from itertools import combinations, product
from .boundary import load_object


def _need(test, why):
    if not test:
        raise ValueError(why)


def _number(x, lo=0, hi=10**9):
    return type(x) is int and lo <= x <= hi


def _matrix(rows, n, lo):
    _need(type(rows) is list and len(rows) == n, "Expected one row per world.")
    _need(type(rows[0]) is list and 1 <= len(rows[0]) <= 8, "Expected 1 to 8 columns.")
    m = len(rows[0])
    _need(all(type(row) is list and len(row) == m and all(_number(v, lo) for v in row)
              for row in rows), "Use rectangular integer rows in the documented range.")
    return m


def _solve(readings, loss, weights, blocks, observed):
    m = len(readings[0])
    _need(type(blocks) is list and 1 <= len(blocks) <= 4 and
          all(_number(k, 1, 4) for k in blocks) and sum(blocks) <= min(4, m),
          "Use 1 to 4 distinct readings in positive batches.")
    _need(type(observed) is list and len(observed) <= len(blocks) and
          all(type(v) is list and len(v) == k and all(_number(x, -10**9) for x in v)
              for k, v in zip(blocks, observed)), "Expected one vector per completed batch.")
    costs = [tuple(w * x for x in row) for w, row in zip(weights, loss)]
    choices = range(len(loss[0]))

    def split(worlds, batch):
        groups = {}
        for i in worlds:
            key = tuple(readings[i][j] for j in batch)
            groups.setdefault(key, []).append(i)
        return {key: tuple(ids) for key, ids in groups.items()}

    @lru_cache(None)
    def visit(worlds, available, depth):
        if depth == len(blocks):
            value, decision = min((sum(costs[i][d] for i in worlds), d) for d in choices)
            return value, (), decision
        best = None
        for batch in combinations(available, blocks[depth]):
            rest = tuple(j for j in available if j not in batch)
            score = sum(visit(group, rest, depth + 1)[0]
                        for group in split(worlds, batch).values())
            if best is None or score < best[0]:
                best = score, batch, None
            if score == 0:
                break  # nonnegative losses, combinations are lexicographically ordered
        return best

    worlds = tuple(range(len(weights)))
    available = tuple(range(m))
    taken = []
    try:
        for depth, values in enumerate(observed):
            _, batch, _ = visit(worlds, available, depth)
            worlds = split(worlds, batch).get(tuple(values), ())
            _need(worlds, "No world in this model predicts that observation history.")
            taken.append(list(batch))
            available = tuple(j for j in available if j not in batch)
        value, batch, decision = visit(worlds, available, len(observed))
        return dict(numerator=value, denominator=sum(weights[i] for i in worlds),
                    next=list(batch), decision=decision, taken=taken, worlds=len(worlds))
    finally:
        visit.cache_clear()


def plan(spec):
    """Optimize a predeclared batch schedule or condition its policy on observed batches."""
    fields = {"readings", "weights", "loss", "blocks"}
    _need(type(spec) is dict and fields <= spec.keys() <= fields | {"observed"},
          "Supply readings, weights, loss, blocks and optionally observed.")
    weights = spec["weights"]
    _need(type(weights) is list and 1 <= len(weights) <= 256 and
          all(_number(w, 1) for w in weights), "Use 1 to 256 positive integer weights.")
    _matrix(spec["readings"], len(weights), -10**9)
    _matrix(spec["loss"], len(weights), 0)
    return _solve(spec["readings"], spec["loss"], weights, spec["blocks"], spec.get("observed", []))


def reports(network, blocks, observed):
    """Expand each synthetic report pattern and state, including shared-source errors."""
    from .source_lab import _FLIPS, _LOSS, _NETWORKS, _PRIOR
    groups = dict(zip(("N0", "N1", "N2", "I"), (*_NETWORKS, tuple(range(8)))))
    _need(type(network) is str and network in groups, "Choose N0, N1, N2 or I.")
    wiring = groups[network]
    patterns, losses, weights = [], [], []
    for state, prior in enumerate(_PRIOR):
        for bits in product((0, 1), repeat=8):
            # Within a group, sum over a shared flip with probability 1/5.
            mass = prior
            for group in sorted(set(wiring)):
                keep, flip = 4, 1
                for j, wire in enumerate(wiring):
                    if wire != group:
                        continue
                    label = state >> 1 if j < 4 else state & 1
                    match = bits[j] == label
                    keep *= 100 - _FLIPS[j] if match else _FLIPS[j]
                    flip *= _FLIPS[j] if match else 100 - _FLIPS[j]
                mass *= keep + flip
            weights.append(mass)
            losses.append(_LOSS[state])
            patterns.append(bits)
    _need(sum(weights) == 100**9 * 5**len(set(wiring)), "Source probabilities do not sum to one.")
    return _solve(patterns, losses, weights, blocks, observed)


def interactive(arg):
    if arg.startswith("{"):
        return plan(load_object(arg))
    parts = arg.split()
    _need(2 <= len(parts) <= 6, "Try plan N2 2+1+1 or plan followed by a JSON object.")
    chunks = parts[1].split("+")
    _need(all(k in ("1", "2", "3", "4") for k in chunks), "Use a schedule such as 2+1+1.")
    _need(all(len(s) <= 4 and set(s) <= {"0", "1"} for s in parts[2:]),
          "Enter completed batches as bit strings.")
    return reports(parts[0], list(map(int, chunks)), [list(map(int, s)) for s in parts[2:]])
