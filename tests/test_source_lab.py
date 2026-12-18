"""Public S301 teaching case and complete enumeration of its study endpoints."""
from fractions import Fraction
from itertools import combinations, product
import json
import unittest

from rockyscience import source_lab as src


def read_three(ids=(2, 4, 7)):
    session = src.SourceLab()
    for report in ids:
        session.acquire({"id": report})
    return session


def forecasts(session):
    used = {i for i, bit in session.describe()["readings"]}
    return {i: session.probe({"op": "forecast", "id": i})["forecast_by_network"]
            for i in range(8) if i not in used}


def proposal(rows, reports):
    return {"reports": reports,
            "losses": [round(rows[report][net]["expected_loss"], 6)
                       for net, report in enumerate(reports)]}


class TestSourceLab(unittest.TestCase):
    def test_published_history_and_choices(self):
        session = read_three()
        before = session.describe()
        self.assertEqual(before["readings"], [[2, 1], [4, 1], [7, 0]])
        posterior = session.probe({"op": "posterior"})
        self.assertEqual(posterior["equal_pairs"], [[0, 1]])
        rows = forecasts(session)
        self.assertEqual(set(rows), {0, 1, 3, 5, 6})
        for group in rows.values():
            for row in group:
                self.assertEqual(set(row), {"p1", "decision_losses_by_bit", "expected_loss"})
                p = row["p1"]
                self.assertTrue(0 < p < 1)
                low, high = map(min, row["decision_losses_by_bit"])
                self.assertAlmostEqual((1-p) * low + p * high, row["expected_loss"])
        # Choose from forecasts just as a reader would, without reading any unread bits.
        best = [min(rows, key=lambda i: rows[i][net]["expected_loss"]) for net in range(3)]
        self.assertNotEqual(best[0], best[1])
        answer = proposal(rows, best)
        self.assertTrue(session.check(answer)["pass"])
        swapped = proposal(rows, [best[1], best[0], best[2]])
        self.assertFalse(session.check(swapped)["pass"])
        for net, cost in enumerate((0.500, 0.531)):
            self.assertAlmostEqual(swapped["losses"][net] - answer["losses"][net], cost, places=3)
        answer["losses"][1] += 0.00001
        self.assertFalse(session.check(answer)["pass"])
        self.assertEqual(before, session.describe())
        self.assertEqual(rows, forecasts(read_three((7, 2, 4))))
        json.dumps([before, posterior, rows], allow_nan=False)

    def test_exact_ties(self):
        session = read_three((0, 2, 4))
        rows = forecasts(session)
        # Networks 1 and 2 retain the same publication decision under either bit.
        for j in rows:
            self.assertTrue(session.check(proposal(rows, [3, j, j]))["pass"])

    def test_meter_and_input_boundary(self):
        session = src.SourceLab()
        prior = session.probe({"op": "posterior"})
        self.assertEqual(prior["posterior_by_network"], [[0.19, 0.22, 0.24, 0.35]] * 3)
        for req in ({"id": True}, {"id": 2, "bit": 0}, {"id": 8}, {"id": -1}, {"id": 0.0}, []):
            with self.assertRaises(ValueError):
                session.acquire(req)
        self.assertEqual(session.describe()["remaining"], 3)
        self.assertFalse(session.check({"reports": [1, 1, 1], "losses": [1, 2, 3]})["pass"])
        response = session.acquire({"id": 2})
        response["bit"] = 0
        session.describe()["readings"].clear()
        for operation, req in [(session.acquire, {"id": 2}), (session.check, {}),
                               (session.probe, {"op": "forecast", "id": 1})]:
            with self.assertRaises(ValueError):
                operation(req)
        self.assertEqual(session.describe()["readings"], [[2, 1]])
        session.acquire({"id": 4})
        session.acquire({"id": 7})
        with self.assertRaises(ValueError):
            session.acquire({"id": 1})
        for req in ({"op": "forecast", "id": 4}, {"op": "forecast", "id": False},
                    {"op": "posterior", "id": 1}, {"op": "best"}, None):
            with self.assertRaises(ValueError):
                session.probe(req)
        self.assertEqual(session.describe()["remaining"], 0)

    def test_follow_example(self):
        session = src.SourceLab()
        example = session.example()
        self.assertEqual(example[0], "lab source")
        for line in example[1:]:
            op, raw = line.split(" ", 1)
            self.assertIn(op, ("acquire", "probe"))
            result = getattr(session, op)(json.loads(raw))
            self.assertNotIn("best", result)
        self.assertEqual(session.describe()["used"], 3)

    def test_invalid_submission(self):
        session = read_three()
        for req in (None, {}, [], {"reports": [0, 0, 0], "losses": []},
                    {"reports": [2, 0, 0], "losses": [1, 2, 3]},
                    {"reports": [False, 0, 0], "losses": [1, 2, 3]},
                    {"reports": [0, 0, 0], "losses": [1, 2, 3], "extra": 3}):
            with self.assertRaises(ValueError):
                session.check(req)
        for bad in (float("nan"), float("inf"), -1, 10**500, False, "2", None):
            with self.assertRaises(ValueError):
                session.check({"reports": [1, 1, 1], "losses": [bad, 2, 2]})

    def test_equal_posteriors_and_strict_reversals(self):
        # Evaluate all 56 triples x 8 bit patterns, including ties in the denominator.
        # Give each report its own independent reversal while preserving all
        # marginal error rates. The original network labels remain visible.
        independent = [tuple(zip(network, range(8))) for network in src._NETWORKS]
        counts = [[0, 0], [0, 0]]
        for ids in combinations(range(8), 3):
            for bits in product((0, 1), repeat=3):
                history = list(zip(ids, bits))
                results = []
                for network in (*src._NETWORKS, *independent):
                    weights = src._masses(history, network)
                    posterior = tuple(Fraction(w, sum(weights)) for w in weights)
                    costs = {}
                    for report in range(8):
                        if report in ids:
                            continue
                        split = src._branches(history, network, report)
                        self.assertEqual(list(map(sum, zip(*split))), weights)
                        costs[report] = src._risk(split)
                    best = min(costs.values())
                    results.append((posterior, {i for i, c in costs.items() if c == best}))
                for tally, rows in zip(counts, (results[:3], results[3:])):
                    for (p, a), (q, b) in combinations(rows, 2):
                        if p == q:
                            tally[0] += 1
                            tally[1] += a.isdisjoint(b)
        self.assertEqual(counts, [[320, 97], [1344, 0]])


if __name__ == "__main__":
    unittest.main()
