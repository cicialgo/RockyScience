"""Exact two-reading experiment. Run python3 -ISB examples/05_two_readings.py."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rockyscience.rig_lab import ACTIONS, ORDERS, best, direct, two_step, quantize, readings, response

MENU = tuple(range(len(ACTIONS)))
ALL = tuple(range(len(ORDERS)))


def require(condition, label):
    if not condition:
        raise ValueError(label)


def fixed(width, actions):
    pairs = []
    for i, j in combinations(actions, 2):
        counts = Counter(zip(readings(i, width), readings(j, width)))
        sizes = counts.values()
        pairs.append((-sum(v==1 for v in sizes), sum(v*v for v in sizes), i, j))
    return min(pairs)


def independent(table):
    """Evaluate policies by assigning each true index its number of indistinguishable peers.

    These bins come from the full linear solve. No greedy chooser, Schur
    response, group splitter or policy routine above is used here.
    """
    singles, ordered, adaptive = [], [], []
    for a, first in enumerate(table):
        first_counts = Counter(first)
        singles.append((-sum(first_counts[x]==1 for x in first), sum(first_counts[x] for x in first), a))
        choices = {}
        for b, second in enumerate(table):
            if a == b:
                continue
            joint = list(zip(first,second))
            counts = Counter(joint)
            bucket = {}
            for pair in joint:
                stats = bucket.setdefault(pair[0], [0, 0, b])
                size = counts[pair]
                stats[0] -= int(size == 1)
                stats[1] += size
            if a < b:
                ordered.append((sum(o[0] for o in bucket.values()), sum(o[1] for o in bucket.values()), a, b))
            for label, metrics in bucket.items():
                if label not in choices or metrics < choices[label]:
                    choices[label] = metrics
        adaptive.append((sum(x[0] for x in choices.values()), sum(x[1] for x in choices.values()), a))
    return (min(singles), min(x for x in ordered if x[3]<3), min(ordered), min(adaptive))


def main():
    reference = [[direct(p, a) for p in ORDERS] for a in MENU]
    error = max(abs(reference[a][i]-response(p,a)) for a in MENU for i,p in enumerate(ORDERS))
    require(error < 1e-12, "Elimination differs from the full solve")
    print(f'Cross-checked {len(MENU)*len(ORDERS)} responses, max absolute error {error:.3g}')
    print('width,design,unique,total,mean_candidates,action_or_first,second_if_fixed')
    for width in (.0005,.002,.005):
        bins = [tuple(quantize(z,width) for z in row) for row in reference]
        require(all(bins[a] == readings(a,width) for a in MENU), "Observation bins or posterior support")
        require(all(len(set(col)) == 1 for col in bins[:3]), "Bare array depends on the permutation")
        first, good, cost = best(ALL,MENU,width)
        rows = ((-good,cost,first), fixed(width,MENU[:3]), fixed(width,MENU), two_step(width))
        require(rows == independent(bins), "Independent policy calculation")
        for name, (negative, cost, *acts) in zip(('single','bare_pair','fixed_pair','adaptive_pair'),rows):
            print(width,name,-negative,len(ALL),f'{cost/len(ALL):.6f}',acts[0],acts[1] if len(acts)>1 else '',sep=',')


if __name__ == '__main__':
    main()
