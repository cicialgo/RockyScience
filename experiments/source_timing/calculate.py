"""Exact Bayes risk for each ordered four-read batch schedule, using Python 3.10+."""
import csv
from decimal import Decimal, localcontext
from fractions import Fraction
from functools import cache
from io import StringIO
from itertools import combinations, product
import json
import sys

# Public teaching parameters from RockyScience source_lab.py (MIT).
PRIOR = (19, 22, 24, 35)
ERRORS = (2, 5, 10, 16, 3, 7, 9, 17)
PARTITIONS = {
    "N0": (0, 0, 0, 1, 2, 3, 4, 5),
    "N1": (0, 1, 2, 3, 4, 4, 4, 5),
    "N2": (1, 1, 1, 0, 1, 0, 0, 0),
    "I": tuple(range(8)),
}
LOSS = ((0, 5, 6, 12), (3, 0, 9, 7), (2, 7, 0, 6), (6, 3, 4, 0))
SCHEDULES = ((4,), (1, 3), (2, 2), (3, 1), (1, 1, 2), (1, 2, 1), (2, 1, 1), (1, 1, 1, 1))
SCALE = 100 * 500**4
HEADER = ("network", "schedule", "rank", "first_batch_sets", "risk_fraction",
          "risk_decimal", "gain_from_4_fraction", "gain_from_4_decimal")


def joint(history, groups):
    """Return SCALE * P(state, history) for each state. Reports appear at most once."""
    result = []
    for state, prior in enumerate(PRIOR):
        sources = {}
        for i, bit in history:
            truth = (state >> 1) if i < 4 else (state & 1)
            p = ERRORS[i] if truth != bit else 100 - ERRORS[i]
            regular, reversed_ = sources.get(groups[i], (4, 1))
            sources[groups[i]] = regular * p, reversed_ * (100 - p)
        # Reserve four denominator factors of 100 and four of 5 for every history.
        weight = prior * 100**(4 - len(history)) * 5**(4 - len(sources))
        for regular, reversed_ in sources.values():
            weight *= regular + reversed_
        result.append(weight)
    return tuple(result)


def optimize(groups):
    """Return every action's joint cost at each history and remaining schedule."""
    table = {}

    @cache
    def visit(history, remaining):
        actions = {}
        if not remaining:
            weights = joint(history, groups)
            for decision, costs in enumerate(zip(*LOSS)):
                actions[decision] = sum(w * c for w, c in zip(weights, costs))
        else:
            used = {i for i, _ in history}
            unread = [i for i in range(8) if i not in used]
            for batch in combinations(unread, remaining[0]):
                total = 0
                for bits in product((0, 1), repeat=len(batch)):
                    extension = history + tuple(zip(batch, bits))
                    total += visit(tuple(sorted(extension)), remaining[1:])
                actions[batch] = total
        table[history, remaining] = actions
        return min(actions.values())

    for schedule in SCHEDULES:
        visit((), schedule)
    return table


def decimal(n):
    # SCALE has only factors 2 and 5. Every displayed decimal terminates.
    with localcontext() as context:
        context.prec = 40
        return format(Decimal(n) / SCALE, "f")


def render():
    text = StringIO()
    writer = csv.writer(text, lineterminator="\n")
    writer.writerow(HEADER)
    for label, groups in PARTITIONS.items():
        table = optimize(groups)
        risks = {s: min(table[(), s].values()) for s in SCHEDULES}
        ordered = sorted(set(risks.values()))
        for schedule in SCHEDULES:
            best = risks[schedule]
            gain = risks[4,] - best
            first = sorted(a for a, c in table[(), schedule].items() if c == best)
            writer.writerow((label, "+".join(map(str, schedule)), ordered.index(best) + 1,
                             json.dumps(first, separators=(",", ":")),
                             Fraction(best, SCALE), decimal(best), Fraction(gain, SCALE), decimal(gain)))
    return text.getvalue()


if __name__ == "__main__":
    sys.stdout.buffer.write(render().encode("ascii"))
