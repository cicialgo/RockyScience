"""Independent exhaustive checks for short, finite observation policies."""
from copy import deepcopy
from itertools import combinations, product
from random import Random
import unittest


def reversal(blocks):
    """One setting routes the next measurement but is absent from the best fixed pair."""
    return {
        "readings": [[0, 0, 0], [0, 1, 0], [1, 0, 0], [1, 0, 1]],
        "loss": [[0, 2, 1, 2], [2, 0, 2, 2], [1, 2, 0, 2], [2, 2, 2, 0]],
        "weights": [1, 1, 1, 1],
        "blocks": list(blocks),
    }


def oracle(spec):
    """Enumerate complete contingent plans, including the decision at every reachable leaf.

    No memoization or minimization inside a subtree. Each child contributes every
    possible continuation, even a strictly worse one. Only use on tiny instances.
    """
    readings = spec["readings"]
    loss = spec["loss"]
    weights = spec["weights"]
    blocks = spec["blocks"]

    def all_costs(worlds, available, depth):
        if depth == len(blocks):
            for decision in range(len(loss[0])):
                yield sum(weights[w] * loss[w][decision] for w in worlds)
            return
        for batch in combinations(available, blocks[depth]):
            yield from conditional_costs(worlds, available, depth, batch)

    def conditional_costs(worlds, available, depth, batch):
        classes = {}
        for w in worlds:
            outcome = tuple(readings[w][i] for i in batch)
            classes.setdefault(outcome, []).append(w)
        unused = [i for i in available if i not in batch]
        choices = [all_costs(group, unused, depth + 1) for group in classes.values()]
        for policy in product(*choices):
            yield sum(policy)

    options = range(len(readings[0]))
    worlds = range(len(readings))
    return {batch: min(conditional_costs(worlds, options, 0, batch))
            for batch in combinations(options, blocks[0])}


class PlannerOracle(unittest.TestCase):
    def check_plan(self, spec):
        from rockyscience.planner import plan

        costs = oracle(spec)
        best = min(costs.values())
        first = min(batch for batch, total in costs.items() if total == best)
        answer = plan(deepcopy(spec))
        self.assertEqual(answer["numerator"], best)
        self.assertEqual(answer["denominator"], sum(spec["weights"]))
        self.assertEqual(answer["next"], list(first))
        return costs

    def test_strict_opening_reversal(self):
        fixed = self.check_plan(reversal([2]))
        adaptive = self.check_plan(reversal([1, 1]))
        self.assertEqual(fixed, {(0, 1): 2, (0, 2): 2, (1, 2): 1})
        self.assertEqual(adaptive, {(0,): 0, (1,): 1, (2,): 1})

    def test_conditional_second_measurement(self):
        for bit, expected in ((0, [1]), (1, [2])):
            spec = reversal([1])
            # Condition on the routing bit, then remove its column from the menu.
            keep = [i for i, row in enumerate(spec["readings"]) if row[0] == bit]
            for key in ("readings", "loss", "weights"):
                spec[key] = [spec[key][i] for i in keep]
            spec["readings"] = [row[1:] for row in spec["readings"]]
            costs = self.check_plan(spec)
            self.assertEqual([i + 1 for (i,), cost in costs.items() if cost == 0], expected)

    def test_fourth_measurement_needed(self):
        # A positive bit rules out world zero. An all-zero prefix still permits
        # every as-yet unmeasured singleton and the zero world.
        spec = {
            "readings": [[0] * 4] + [[int(i == j) for j in range(4)] for i in range(4)],
            "loss": [[0, 1]] + [[1, 0] for _ in range(4)],
            "weights": [9, 2, 3, 4, 5],
            "blocks": [1, 1, 1],
        }
        self.assertEqual(min(self.check_plan(spec).values()), 2)
        for blocks in ([4], [1, 3], [2, 2], [3, 1], [1, 1, 2],
                       [1, 2, 1], [2, 1, 1], [1, 1, 1, 1]):
            with self.subTest(blocks=blocks):
                spec["blocks"] = blocks
                self.assertEqual(set(self.check_plan(spec).values()), {0})

    def test_unresolved_copies_and_unreduced_risk(self):
        # Even after both reports there are indistinguishable worlds. Each
        # duplicate carries its own prior mass, with no extra independent draw.
        spec = {"readings": [[-2, 7], [-2, 7], [3, 0], [3, 0]],
                "loss": [[0, 2], [1, 0], [1, 0], [0, 2]],
                "weights": [4, 2, 2, 4], "blocks": [1, 1]}
        self.assertEqual(self.check_plan(spec), {(0,): 4, (1,): 4})

    def test_capacity_and_tie_break(self):
        # Single possible observation, so exhaustive terminal enumeration stays small.
        spec = {"readings": [[0] * 8 for _ in range(256)],
                "loss": [[int(i % 8 != j) for j in range(8)] for i in range(256)],
                "weights": [1] * 256, "blocks": [4]}
        costs = self.check_plan(spec)
        self.assertEqual(len(costs), 70)
        self.assertEqual(set(costs.values()), {224})

    def test_seeded_small_policies(self):
        rng = Random(1701)
        for case in range(48):
            rows = rng.randint(2, 5)
            n = rng.randint(2, 4)
            decisions = rng.randint(2, 3)
            budget = rng.randint(1, min(3, n))
            cuts = [0] + [i for i in range(1, budget) if rng.randrange(2)] + [budget]
            spec = {
                "readings": [[rng.randrange(-1, 2) for _ in range(n)] for _ in range(rows)],
                "loss": [[rng.randrange(9) for _ in range(decisions)] for _ in range(rows)],
                "weights": [rng.randint(1, 12) for _ in range(rows)],
                "blocks": [end - start for start, end in zip(cuts, cuts[1:])],
            }
            with self.subTest(case=case):
                self.check_plan(spec)


if __name__ == "__main__":
    unittest.main()
