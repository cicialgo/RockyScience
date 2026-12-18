"""Exact finite-world minimax planning for scalar targets and set-valued readings."""
from __future__ import annotations

from functools import lru_cache
from itertools import product

from .boundary import load_object


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def _integer(x):
    return type(x) is int and 0 <= x <= 10**9


def _spec(obj):
    fields = {"targets", "codes", "budget"}
    _check(type(obj) is dict and fields <= obj.keys() <= fields | {"observed"},
           "Provide targets, codes, budget and optionally observed.")
    targets, codes = obj["targets"], obj["codes"]
    _check(type(targets) is list and 1 <= len(targets) <= 96 and all(map(_integer, targets)),
           "Use 1 to 96 nonnegative integer targets up to 10^9.")
    _check(type(codes) is list and len(codes) == len(targets)
           and type(codes[0]) is list and 1 <= len(codes[0]) <= 8, "Provide 1 to 8 queries per world.")
    masks = [{} for _ in codes[0]]
    for i, row in enumerate(codes):
        _check(type(row) is list and len(row) == len(masks), "Use a rectangular code table.")
        for options, index in zip(row, masks):
            _check(type(options) is list and 1 <= len(options) <= 16 and all(map(_integer, options))
                   and len(set(options)) == len(options), "Give distinct admissible codes for each reading.")
            for code in options:
                index[code] = index.get(code, 0) | (1 << i)
            _check(len(index) <= 32, "Use at most 32 possible codes per query.")
    budget, seen = obj["budget"], obj.get("observed", [])
    _check(_integer(budget) and budget <= 6, "Use a total measurement budget from 0 to 6.")
    _check(type(seen) is list and len(seen) <= budget, "Observation count exceeds the total budget.")
    remaining = (1 << len(targets)) - 1
    for pair in seen:
        _check(type(pair) is list and len(pair) == 2 and all(map(_integer, pair))
               and pair[0] < len(masks), "Expected an observed pair [query,code].")
        remaining &= masks[pair[0]].get(pair[1], 0)
        _check(remaining, "The observed codes exclude every world.")
    return targets, masks, remaining, budget - len(seen)


def bound(obj):
    """Return an exact worst-case error radius for a specified set of hypotheses.

    Each query has a fixed set of admissible outputs in every world. A world
    stays fixed. Any of its admissible outputs can occur on a given probe.
    Shared errors should be represented by expanding the possible worlds.
    """
    targets, masks, initial, steps = _spec(obj)
    ordered = sorted(range(len(targets)), key=lambda i: (targets[i], i))
    work = 0

    @lru_cache(None)
    def limits(worlds):
        a = next(i for i in ordered if worlds >> i & 1)
        b = next(i for i in reversed(ordered) if worlds >> i & 1)
        return a, b, (targets[b] - targets[a] + 1) // 2

    @lru_cache(None)
    def visit(worlds, k):
        nonlocal work
        best = limits(worlds)[2]
        action = None
        if k and best:
            for j, index in enumerate(masks):
                distinct = {m & worlds for m in index.values()}
                distinct.discard(0)
                # If the adversary can leave this set unchanged, spending one
                # observation cannot strictly improve the optimal k-step value
                # over a shorter policy on the same set. Resolve ties by stopping.
                if worlds in distinct:
                    continue
                worst = 0
                for part in sorted(distinct, key=int.bit_count, reverse=True):
                    work += 1
                    _check(work <= 250000, "Exact search too large. Reduce worlds, queries or budget.")
                    worst = max(worst, visit(part, k-1)[0])
                    if worst >= best:
                        break
                if worst < best:
                    best, action = worst, j
                    if not best:
                        break
        return best, action

    try:
        r, q = visit(initial, steps)
        low, high, now = limits(initial)
        branches = [] if q is None else [
            dict(code=c, worlds=(m & initial).bit_count(), radius=visit(m & initial, steps-1)[0])
            for c, m in sorted(masks[q].items()) if m & initial]
        return dict(worlds=initial.bit_count(), remaining=steps, span=[targets[low], targets[high]],
                    witnesses=[low, high], estimate_now=(targets[low]+targets[high])//2,
                    radius_now=now, radius=r, next=q, branches=branches)
    finally:
        limits.cache_clear()
        visit.cache_clear()


def circuit(mode, budget, observed):
    _check(mode in ("low", "both"), "Use low or both for the two-resistor experiment.")
    actions = list(product((0, 1), (1,) if mode == "low" else (1, 6)))
    worlds = list(product(range(3, 9), repeat=2))
    values = [[sorted({(w[k]*current+d)//4 for d in (-1, 0, 1)}) for k, current in actions]
              for w in worlds]
    result = bound(dict(targets=[sum(w) for w in worlds], codes=values, budget=budget, observed=observed))
    result.update(actions=[dict(index=i, resistor=k, current_mA=a) for i, (k,a) in enumerate(actions)],
                  endpoint_devices=[list(worlds[j]) for j in result["witnesses"]])
    return result


def interactive(arg):
    if arg.startswith("{"):
        return bound(load_object(arg))
    words = arg.split()
    _check(2 <= len(words) <= 8, "Enter bound low 2, bound both 2 or bound both 2 1=7.")
    seen = []
    for pair in words[2:]:
        j, _, y = pair.partition("=")
        _check(j.isdecimal() and y.isdecimal(), "Use query=code, with zero-based query indices.")
        seen.append([int(j), int(y)])
    return circuit(words[0], int(words[1]), seen)
