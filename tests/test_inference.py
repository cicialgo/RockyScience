"""Independent numerical checks for the two public inference probes."""
from contextlib import redirect_stdout
from copy import deepcopy
from fractions import Fraction as F
from io import StringIO
from itertools import combinations
import json
import math
import random
import unittest
from unittest.mock import patch

from rockyscience import InstrumentRegistry
from rockyscience.cli import main


def survey():
    return dict(op="fay_brr_covariance", rho=0.5, components=[
        dict(estimate=10, replicates={"a": 9, "b": 11, "c": 9, "d": 11}),
        dict(estimate=5, replicates={"d": 4, "b": 5, "a": 6, "c": 7})])


def moment(v, left, right):
    return dict(values=v, lower=left, upper=right)


def model():
    return dict(op="partial_identification", payoff=[0, 1, 0], moments=[
        moment([0, 0, 1], 0.25, 0.25), moment([0, 1, 1], 0.4, 0.65)])


def vertices(req):
    """Enumerate intersections in two dimensions with x3 = 1 - x1 - x2."""
    constraints = [(-1, 0, 0), (0, -1, 0), (1, 1, 1)]
    for item in req["moments"]:
        x, y, z = item["values"]
        constraints.append((x-z, y-z, item["upper"]-z))
        constraints.append((z-x, z-y, z-item["lower"]))
    u, v, w = req["payoff"]
    for (a, b, c), (d, e, f) in combinations(constraints, 2):
        determinant = a*e - b*d
        if determinant:
            x = F(c*e - f*b, determinant)
            y = F(a*f - c*d, determinant)
            if all(i*x + j*y <= k for i, j, k in constraints):
                yield u*x + v*y + w*(1-x-y)


class Inference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = InstrumentRegistry(include_user=False)

    def probe(self, req):
        return self.registry.probe("scholar", req)

    def test_names_and_pure_inputs(self):
        adapter = self.registry.adapter("scholar")
        for req in (survey(), model()):
            before = deepcopy(req)
            self.assertIn(req["op"], adapter.status(None).capabilities)
            result = self.probe(req)
            self.assertEqual(result, adapter.probe(req, history=[{"response": "irrelevant"}]))
            self.assertEqual(before, req)
            self.assertEqual(result, json.loads(json.dumps(result, allow_nan=False)))
            self.assertFalse({"public_pass", "strong_pass", "grade"}.intersection(result))
            for key in ("path", "held_out", "mode", "history"):
                with self.assertRaises(ValueError):
                    self.probe({**req, key: "unsupported"})

    def test_fay_uses_matching_ids_and_full_estimates(self):
        req = survey()
        out = self.probe(req)
        self.assertEqual(out["replicate_count"], 4)
        self.assertEqual(out["covariance"], [[4, -4], [-4, 6]])
        self.assertEqual(out["standard_errors"], [2, math.sqrt(6)])
        self.assertEqual(self.probe(dict(req, rho=0))["covariance_exact"],
                         [["1", "-1"], ["-1", "3/2"]])
        for item in req["components"]:
            item["replicates"] = dict(sorted(item["replicates"].items()))
        self.assertEqual(out, self.probe(req))

    def test_fay_exact_scaling_and_singular_case(self):
        req = survey()
        req["components"] = [dict(estimate=1.2, replicates={"e": 1.1, "f": 1.3})] * 2
        self.assertEqual(self.probe(req)["covariance_exact"], [["1/25"]*2]*2)
        req["components"][0]["estimate"] = 1.3
        self.assertEqual(self.probe(req)["covariance_exact"], [["2/25"]*2]*2)

    def test_duplicate_headers_rejected_by_terminal_parser(self):
        commands = 'probe scholar {"op":"fay_brr_covariance","rho":0,"components":' \
                   '[{"estimate":1,"replicates":{"a":2,"a":3,"b":4}}]}\n'
        for req in [survey(), model()]:
            commands += "probe scholar " + json.dumps(req) + "\n"
        out = StringIO()
        with patch("sys.stdin", StringIO(commands+"quit\n")), redirect_stdout(out):
            self.assertEqual(main(["tui"]), 1)
        self.assertEqual(out.getvalue().count("Error:"), 1)
        self.assertIn("covariance_exact", out.getvalue())
        self.assertIn("upper_certificate", out.getvalue())

    def test_fay_reject_malformed(self):
        req = survey()
        first = req["components"][0]
        for bad in [None, [], [None], [first]*17, [dict(first, extra=0)]]:
            with self.assertRaises(ValueError):
                self.probe(dict(req, components=bad))
        for reps in (None, [], {}, {"only": 1}, {"a": 1, "b": 2}, {"": 1, "b": 2},
                     {"a": 1, "b": 3, "c": 4, "e": 5}, {"a": 1, 2: 3},
                     {"a": 2, "../": 4}, {"a": 2, "z"*49: 4}, {str(i): i for i in range(257)}):
            with self.assertRaises(ValueError):
                self.probe(dict(req, components=[first, dict(first, replicates=reps)]))
        for rho in (-0.1, 1, 2):
            with self.assertRaises(ValueError):
                self.probe(dict(req, rho=rho))

    def test_bad_numbers(self):
        for bad in (True, False, "1", 1e-16, 1e15, 10**800, -math.inf, math.inf, math.nan, None, []):
            for req, path in [(survey(), ("rho",)), (survey(), ("components", 0, "estimate")),
                              (survey(), ("components", 1, "replicates", "a")),
                              (model(), ("payoff", 0)), (model(), ("moments", 0, "lower")),
                              (model(), ("moments", 0, "values", 1))]:
                obj = req
                for name in path[:-1]:
                    obj = obj[name]
                obj[path[-1]] = bad
                with self.assertRaises(ValueError):
                    self.probe(req)

    def verify_witness(self, req, result):
        c = [F(str(v)) for v in req["payoff"]]
        for name, sign in (("lower", -1), ("upper", 1)):
            cert = result[name + "_certificate"]
            x = list(map(F, cert["mixture"]))
            dual = list(map(F, cert["dual"]))
            self.assertEqual(len(x), len(c))
            self.assertEqual(len(dual), 2 + 2*len(req["moments"]))
            self.assertEqual(sum(x), 1)
            self.assertGreaterEqual(min(x+dual), 0)
            cost = [dual[0]-dual[1]]*len(x)
            support = cost[0]
            for i, item in enumerate(req["moments"], 1):
                a, b = dual[2*i:2*i+2]
                values = [F(str(v)) for v in item["values"]]
                lo, hi = F(str(item["lower"])), F(str(item["upper"]))
                mu = sum(w*y for w, y in zip(x, values))
                self.assertTrue(lo <= mu <= hi)
                support += a*hi - b*lo
                cost = [v+(a-b)*y for v, y in zip(cost, values)]
            self.assertTrue(all(t >= sign*v for t, v in zip(cost, c)))
            expected = F(cert["value"])
            self.assertEqual(support, sign * expected)
            self.assertEqual(sum(w*v for w, v in zip(x, c)), expected)
            self.assertEqual(result[name], float(expected))

    def test_monotone_response(self):
        req = model()
        result = self.probe(req)
        self.assertEqual(result["lower_certificate"]["value"], "3/20")
        self.assertEqual(result["upper_certificate"]["value"], "2/5")
        self.verify_witness(req, result)

    def test_degenerate_feasible_models(self):
        for c, rows in [([-2, 4, 1], []), ([2], []),
                        ([-1, -2], [moment([0, 0], 0, 0)]),
                        ([3, -1, 7], [moment([1, -1, 0], 0, 0)] * 3),
                        ([0, 1, 2], [moment([3, 0, 0], 1, 1), moment([0, 3, 0], 1, 1)]),
                        (list(range(16)), [moment([1]*16, 1, 1)]*24)]:
            req = dict(model(), payoff=c, moments=rows)
            self.verify_witness(req, self.probe(req))

    def test_mixture_random_vertex_crosscheck(self):
        rng = random.Random(5508)
        feasible = 0
        for _ in range(96):
            def row():
                return [rng.randint(-4, 4) for _ in range(3)]
            moments = [moment(row(), *sorted(row()[:2])) for _ in range(3)]
            req = dict(model(), payoff=row(), moments=moments)
            values = list(vertices(req))
            if values:
                feasible += 1
                result = self.probe(req)
                self.assertEqual(F(result["lower_certificate"]["value"]), min(values))
                self.assertEqual(F(result["upper_certificate"]["value"]), max(values))
                self.verify_witness(req, result)
            else:
                with self.assertRaisesRegex(ValueError, "No probability mixture"):
                    self.probe(req)
        self.assertTrue(0 < feasible < 96)

    def test_malformed_mixture(self):
        req = model()
        first = req["moments"][0]
        for v in ([], [1, 2], None, [0]*17, "abc"):
            with self.assertRaises(ValueError):
                self.probe(dict(req, payoff=v))
        for rows in ([None], {}, [dict(first, upper=0)], [dict(first, values=[0])],
                     [dict(first, values=None)], [first]*25, [dict(first, path="file")]):
            with self.assertRaises(ValueError):
                self.probe(dict(req, moments=rows))


if __name__ == "__main__":
    unittest.main()
