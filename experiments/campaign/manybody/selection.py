"""Exact policy comparisons for a fixed set of six scans. No specimen, logs or grader."""
from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
from math import comb, prod
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kernel

CHANNELS = range(25)
MODELS = range(32)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def analysis():
    columns = tuple(tuple(kernel._pq_code(k, q, b) for k in MODELS)
                    for q in range(5) for b in range(5))
    pairs = tuple(combinations(MODELS, 2))
    masks = [sum((col[i] == col[j]) << p for p, (i, j) in enumerate(pairs)) for col in columns]

    # A distance <= 2 in six positions implies equality on at least four.
    def good(panel):
        return all(not (masks[a] & masks[b] & masks[c] & masks[d])
                   for a, b, c, d in combinations(panel, 4))

    panels = [p for p in combinations(CHANNELS, 6) if good(p)]
    ways = Counter(s for p in panels for n in range(7) for s in combinations(p, n))
    for n in range(7):
        require(sum(w for s, w in ways.items() if len(s) == n) == len(panels)*comb(6, n),
                "double counting")

    @lru_cache(maxsize=None)
    def statistics(s):
        sizes = Counter(zip(*(columns[i] for i in s))).values()
        distance = [(1 << len(pairs)) - 1] + [0] * len(s)
        # Each bit tracks one labeled model pair. Agreement leaves its bin
        # unchanged. Disagreement moves it up by one. Update in descending order.
        for i in s:
            mask = masks[i]
            for k in range(len(s), -1, -1):
                distance[k] = (distance[k] & mask) | (distance[k-1] & ~mask if k else 0)
        hist = tuple(bitmap.bit_count() for bitmap in distance)
        require(sum(hist) == 496 and hist[0] == sum(comb(n, 2) for n in sizes), "distances")
        return {"distinct":len(sizes), "distance":next(i for i, v in enumerate(hist) if v),
                "pairs":hist, "entropy_product":prod(n**n for n in sizes)}

    def candidates(s):
        return [tuple(sorted((*s, k))) for k in CHANNELS if k not in s]

    def tied(s, score):
        options = candidates(s)
        best = max(score(statistics(a)) for a in options)
        return [a for a in options if score(statistics(a)) == best]

    def policy(score):
        current = {():Fraction(1)}
        mass = []
        for n in range(6):
            future = defaultdict(Fraction)
            for s, probability in current.items():
                choices = tied(s, score)
                share = probability / len(choices)
                for a in choices:
                    if ways[a]:
                        future[a] += share
            # Failed paths cannot reenter. Never renormalize after dropping them.
            current = future
            mass.append(sum(future.values(), Fraction(0)))
        return [str(v) for v in mass]

    # Same two scans followed by two different decisions.
    choices = {}
    for q, b in ((4,1), (1,3)):
        scans = tuple(sorted((12, 13, 5*q+b)))
        result = statistics(scans)
        choices[f"{q},{b}"] = dict(distinct_signatures=result["distinct"],
                                   minimum_hamming_distance=result["distance"],
                                   safe_completions=ways[scans])

    policies = {
        "distinct":lambda x: x["distinct"],
        # For a uniform prior, entropy is log(32) - sum(n log n) / 32.
        "entropy":lambda x: -x["entropy_product"],
        "minimum_distance":lambda x: x["distance"],
        "distance_then_distinct":lambda x: (x["distance"], x["distinct"]),
        "fewest_close_pairs":lambda x: tuple(-k for k in x["pairs"]),
    }
    survival = {k:policy(rule) for k, rule in policies.items()}
    survival["uniform"] = [str(Fraction(sum(len(s) == n for s in ways),comb(25,n))) for n in range(1,7)]
    # Assess a favorable strategy outside its own reachable histories as well.
    exceptions = [s for s in ways if len(s)<6 and
                  all(not ways[a] for a in tied(s, policies["fewest_close_pairs"]))]
    require(len(exceptions)==4 and all(len(x)==3 for x in exceptions), "off-path failures")
    result = dict(intensities=800, panels=comb(25, 6), valid_panels=len(panels),
                  viable_prefixes=[sum(len(s)==n for s in ways) for n in range(7)],
                  third_scan=choices, greedy_probability=survival["distinct"][-1])
    return dict(panel_study=result, survival=survival, failed_prefixes=len(exceptions))


def main():
    data = analysis()
    expected = json.loads((HERE/"selection.json").read_bytes())
    require(data == expected, "different published result")
    import subprocess
    other = subprocess.check_output([sys.executable,"-ISB",str(HERE/"independent.py")],
                                    cwd=HERE, stdin=subprocess.DEVNULL,timeout=180)
    require(json.loads(other) == data["panel_study"], "real-space calculation differs")
    print(json.dumps(data, sort_keys=True))


if __name__=="__main__":
    main()
