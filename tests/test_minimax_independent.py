"""Check minimax values by enumerating complete contingent plans on small examples."""
from copy import deepcopy
from itertools import product
import json
import random
import unittest

from rockyscience.uncertainty import bound, circuit, interactive


def best_integer(values):
    """Try every integer estimate. Only used for the small synthetic cases."""
    return min((max(abs(x-v) for v in values), x)
               for x in range(min(values), max(values)+1))


def route(spec, survivors, labels, depth):
    """Score one complete binary decision tree by tracing every world's reading tapes."""
    leaves = {}
    for i in survivors:
        for tape in product((0, 1), repeat=depth):
            node = 0
            for bit in tape:
                q = labels[node]
                if bit not in spec["codes"][i][q]:
                    break
                node = 2*node + 1 + bit
            else:
                leaves.setdefault(node, set()).add(spec["targets"][i])
    return max(best_integer(values)[0] for values in leaves.values())


def exhaustive(spec, survivors, depth):
    # Early stops can be padded with arbitrary reads and their results ignored.
    # No candidate-set pruning, recursion or Bellman updates are used here.
    if not depth:
        return best_integer([spec["targets"][i] for i in survivors])[0], {}
    queries = range(len(spec["codes"][0]))
    scores = {q: float("inf") for q in queries}
    for tree in product(queries, repeat=2**depth-1):
        scores[tree[0]] = min(scores[tree[0]], route(spec, survivors, tree, depth))
    return min(scores.values()), scores


class TestIndependentMinimax(unittest.TestCase):
    def check_binary(self, spec):
        original = deepcopy(spec)
        report = bound(spec)
        self.assertEqual(spec, original)
        obs = spec.get("observed", [])
        survivors = [i for i, row in enumerate(spec["codes"])
                     if all(code in row[q] for q, code in obs)]
        depth = spec["budget"] - len(obs)
        targets = [spec["targets"][i] for i in survivors]
        now, estimate = best_integer(targets)
        optimum, by_action = exhaustive(spec, survivors, depth)
        self.assertEqual(report["remaining"], depth)
        self.assertEqual(report["worlds"], len(survivors))
        self.assertEqual(report["span"], [min(targets), max(targets)])
        self.assertEqual((report["radius_now"], report["estimate_now"]), (now, estimate))
        self.assertEqual(report["radius"], optimum)
        for world, target in zip(report["witnesses"], report["span"], strict=True):
            self.assertIn(world, survivors)
            self.assertEqual(spec["targets"][world], target)
        action = report["next"]
        if optimum == now:
            self.assertIsNone(action)
            self.assertEqual(report["branches"], [])
        else:
            self.assertIn(action, by_action)
            self.assertEqual(by_action[action], optimum)
            branches = []
            for code in (0, 1):
                group = [i for i in survivors if code in spec["codes"][i][action]]
                if group:
                    radius, _ = exhaustive(spec, group, depth-1)
                    branches.append(dict(code=code, worlds=len(group), radius=radius))
            self.assertEqual(report["branches"], branches)
        return report

    def test_exhaustive_small_noisy_sensors(self):
        rng = random.Random(4709)
        cells = ([0], [1], [1, 0])
        for case in range(75):
            rows, cols = rng.randint(2, 6), rng.randint(1, 3)
            table = [[list(rng.choice(cells)) for _ in range(cols)] for _ in range(rows)]
            observations = []
            if case % 3 == 0:
                q = rng.randrange(cols)
                observations.append([q, rng.choice(table[0][q])])
            with self.subTest(case=case):
                self.check_binary(dict(targets=[rng.randrange(11) for _ in range(rows)],
                                       codes=table, observed=observations,
                                       budget=len(observations)+case%2+1))

    def test_noise_makes_branching_strictly_better_than_fixed_pairs(self):
        spec = dict(targets=[0, 2, 5, 9], budget=2, codes=[
            [[0], [0], [0, 1]], [[0], [1], [0, 1]],
            [[1], [0, 1], [0]], [[1], [0, 1], [1]],
        ])
        fixed = min(route(spec, range(4), (a, b, b), 2)
                    for a, b in product(range(3), repeat=2))
        self.assertGreater(fixed, 0)
        first = self.check_binary(spec)
        self.assertEqual((first["next"], first["radius"]), (0, 0))
        for bit in (0, 1):
            second = self.check_binary(dict(spec, observed=[[0, bit]]))
            self.assertEqual(second["next"], bit+1)

    def test_all_three_step_policies(self):
        spec = dict(targets=[7, 3, 0, 5, 9, 4, 2, 6], budget=3,
                    codes=[[[v] for v in bits] for bits in product((0, 1), repeat=3)])
        report = self.check_binary(spec)
        self.assertEqual((report["next"], report["radius"]), (0, 0))

    def test_ties_and_unchanged_worst_case(self):
        spec = dict(targets=[5, 0, 5, 2, 0], budget=0, codes=[[[1]]] * 5)
        report = self.check_binary(spec)
        self.assertEqual((report["estimate_now"], report["radius_now"]), (2, 3))
        # The signal splits duplicate endpoint worlds but leaves each span unchanged.
        unchanged = dict(targets=[0, 5, 5, 0], budget=2,
                         codes=[[[0]], [[0]], [[1]], [[1]]])
        self.assertIsNone(self.check_binary(unchanged)["next"])
        tied = dict(targets=[0, 2], codes=[[[0], [0]], [[1], [1]]], budget=1)
        self.assertEqual(self.check_binary(tied)["next"], 0)
        redundant = dict(targets=[0, 2], codes=[[[0], [0]], [[0], [1]]], budget=2)
        self.assertEqual(self.check_binary(redundant)["radius"], 0)
        same = dict(targets=[3, 3], codes=[[[0]], [[1]]], budget=2)
        self.assertIsNone(self.check_binary(same)["next"])

    def test_repeated_reads_have_a_common_world(self):
        spec = dict(targets=[1, 4, 8], codes=[[[11]], [[11, 29]], [[29]]], budget=6)
        report = bound(spec)
        self.assertEqual(report["radius"], 2)
        self.assertEqual(report["branches"], [
            dict(code=11, worlds=2, radius=2), dict(code=29, worlds=2, radius=2)])
        same = bound(dict(spec, observed=[[0, 11], [0, 11]]))
        self.assertEqual((same["worlds"], same["remaining"], same["next"]), (2, 4, None))
        changed = bound(dict(spec, observed=[[0, 11], [0, 29]]))
        self.assertEqual((changed["worlds"], changed["span"], changed["radius"]), (1, [4, 4], 0))
        self.assertEqual(changed["witnesses"], [1, 1])
        with self.assertRaises(ValueError):
            bound(dict(spec, codes=[[[11]], [[11]], [[29]]], observed=[[0, 11], [0, 29]]))

    def test_duplicate_branch_masks_and_large_integers(self):
        spec = dict(targets=[0, 10**9], codes=[[[17, 1]], [[10**9, 22]]], budget=1)
        report = bound(spec)
        self.assertEqual(report["radius_now"], 500000000)
        self.assertEqual(report["branches"],
                         [dict(code=x, worlds=1, radius=0) for x in (1, 17, 22, 10**9)])
        self.assertEqual(interactive(json.dumps(spec)), report)
        wide = bound(dict(targets=[0]*95+[1], codes=[[[0]]]*95+[[[1]]], budget=1))
        self.assertEqual((wide["worlds"], wide["radius"]), (96, 0))
        self.assertEqual(wide["branches"][-1]["worlds"], 1)

    def test_circuit_ranges_and_coarse_resolution(self):
        # Every low current reading can return 1 for all six resistances.
        for budget in (0, 1, 2, 6):
            low = circuit("low", budget, [])
            self.assertEqual((low["radius"], low["next"], low["span"]), (5, None, [6, 16]))
            self.assertEqual(low["endpoint_devices"], [[3, 3], [8, 8]])
        # The six high current code sets are disjoint for each device.
        self.assertEqual(interactive("both 1")["radius"], 3)
        self.assertEqual(circuit("both", 2, [])["radius"], 0)
        partial = interactive("both 2 1=7")
        self.assertEqual((partial["worlds"], partial["next"], partial["span"]), (6, 3, [8, 13]))
        final = interactive("both 2 1=7 3=11")
        self.assertEqual((final["span"], final["remaining"], final["radius"]), ([13, 13], 0, 0))
        self.assertEqual(final["endpoint_devices"], [[5, 8], [5, 8]])

    def test_reject_invalid_specs(self):
        valid = dict(targets=[0], codes=[[[1]]], budget=1)
        invalid = [
            None, [], {}, dict(valid, extra=True), dict(valid, targets=[]),
            dict(valid, targets=[0]*97, codes=[[[0]]]*97),
            dict(valid, targets=[0, 1], codes=[[[0]], [[1], [0]]]),
            dict(valid, targets=list(range(33)), codes=[[[i]] for i in range(33)]),
        ]
        for x in (-1, 10**9+1, True, 1.0, "0", None):
            invalid.extend((dict(valid, targets=[x]), dict(valid, codes=[[[x]]]),
                            dict(valid, budget=x)))
        invalid.extend(dict(valid, budget=v) for v in (7, 8))
        invalid.extend(dict(valid, codes=v) for v in
                       ([], [None], [[]], [[1]], [[[]]], [[[1, 1]]],
                        [[[0]]*9], [[list(range(17))]]))
        invalid.extend(dict(valid, observed=v) for v in
                       (None, [0], [[0]], [[0, 1, 2]], [[0, 1], [0, 1]],
                        [[False, 1]], [[0, True]], [[1, 1]], [[0, 2]], [[-1, 1]]))
        for case, spec in enumerate(invalid):
            with self.subTest(case=case), self.assertRaises(ValueError):
                bound(spec)

    def test_reject_invalid_interactive_inputs(self):
        for text in ("", "other 2", "both 7", "both 1 4=7", "low 1 0=9",
                     "both 2 1=7 1=8", "both 2 1==7", "both 1 1=-1",
                     '{"targets":[1],"codes":[[[0]]],"budget":1,"budget":0}',
                     '{"targets":[NaN],"codes":[[[0]]],"budget":1}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                interactive(text)
