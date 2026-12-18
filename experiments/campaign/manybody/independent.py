"""Recompute PQ05 first choices from the 800 public spectral intensities.

Run python3 -ISB independent.py. The only numerical input is independent(k)
in census.py. No specimen, measurements, grader, agent logs, code tables or
precomputed search results are loaded. All finite counts use integer or
rational arithmetic after quantization. The probability concerns a fixed
six-scan design rule with random tie breaking and no response conditioning.
"""
from fractions import Fraction
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations
import json
import math
from pathlib import Path

popcount = getattr(int, "bit_count", lambda n: bin(n).count("1"))


def require(ok, label):
    if not ok:
        raise ArithmeticError(label)


def spectra():
    here = Path(__file__).resolve().parent
    src = here / "census.py"
    if not src.is_file() and (here.parent.name, here.name) == ("extension", "census"):
        src = here.parents[1] / "research" / "manybody" / "census.py"
    spec = spec_from_file_location("real_spin_census", src)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    values = [module.independent(k) for k in range(32)]
    require(all(len(row) == 25 for row in values), "incomplete spectrum")
    bins = [[8 * math.log1p(12 * x) for x in row] for row in values]
    require(all(z >= 0 and abs(z - round(z)) > 0.0003 for row in bins for z in row),
            "unstable detector bin")
    return [[min(31, math.floor(z)) for z in row] for row in bins]


def count_designs(rows, budget):
    """One bit per channel for every model pair that it distinguishes."""
    width = len(rows[0])
    channels = [1 << i for i in range(width)]
    pair_masks = {sum(bit for bit, x, y in zip(channels, a, b) if x != y)
                  for a, b in combinations(rows, 2)}
    constraints = sorted(pair_masks, key=popcount)
    # Minimum distance three means every pair differs in at least three
    # selected coordinates. Early rejection does not discard any valid panel.
    solutions = []
    for subset in combinations(channels, budget):
        panel = sum(subset)
        if all(popcount(panel & mask) >= 3 for mask in constraints):
            solutions.append(panel)

    viable = [set() for _ in range(budget + 1)]
    for panel in solutions:
        part = panel
        while part:
            viable[popcount(part)].add(part)
            part = (part - 1) & panel
        viable[0].add(0)

    # Each channel uses a separate five-bit slot. Comparing projected integers
    # is equivalent to comparing ideal strings in any common channel order.
    slots = [31 << (5 * i) for i in range(width)]
    packed = [sum(c << (5 * i) for i, c in enumerate(row)) for row in rows]

    @lru_cache(maxsize=None)
    def chance(part):
        n = popcount(part)
        if part not in viable[n]:
            return Fraction(0)
        if n == budget:
            return Fraction(1)
        selected = sum(s for s, bit in zip(slots, channels) if part & bit)
        counts = {bit: len({v & (selected | slot) for v in packed})
                  for bit, slot in zip(channels, slots) if not part & bit}
        highest = max(counts.values())
        ties = [bit for bit, value in counts.items() if value == highest]
        # Include tied choices that have no valid continuation in the divisor.
        return sum(chance(part | bit) for bit in ties) / len(ties)

    return solutions, [len(v) for v in viable], chance(0)


def third_choice(rows, solutions, q, band):
    prefix = (5 * 2 + 2, 5 * 2 + 3, 5 * q + band)
    words = [tuple(row[i] for i in prefix) for row in rows]
    distances = [sum(x != y for x, y in zip(a, b)) for a, b in combinations(words, 2)]
    required = sum(1 << i for i in prefix)
    return dict(distinct_signatures=len(set(words)),
                minimum_hamming_distance=min(distances),
                safe_completions=sum((p & required) == required for p in solutions))


def test_small():
    # Two distinguishable models, three informative channels, one constant.
    # Greedy avoids the constant at the first step. Once the two models are
    # separated all unused channels tie, giving success (2/3)(1/2).
    panels, viable, p = count_designs([[0, 0, 0, 0], [1, 1, 1, 0]], 3)
    require(panels == [7] and viable == [1, 3, 3, 1] and p == Fraction(1, 3),
            "nonuniform number of tied choices")
    require(count_designs([[0, 0, 0], [1, 1, 0]], 3) == ([], [0] * 4, 0),
            "distance two is insufficient")
    require(count_designs([[0] * 4, [31] * 4], 3)[2] == 1, "all choices valid")


def main():
    test_small()
    rows = spectra()
    solutions, viable, probability = count_designs(rows, 6)
    choices = {f"{q},{b}": third_choice(rows, solutions, q, b)
               for q, b in ((4, 1), (1, 3))}
    print(json.dumps(dict(intensities=sum(map(len, rows)), panels=math.comb(25, 6),
                          valid_panels=len(solutions), viable_prefixes=viable,
                          third_scan=choices, greedy_probability=str(probability)),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
