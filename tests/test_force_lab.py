"""Checks for the public nine-site force study, including its measurement boundary."""
import json
import math
import unittest
from unittest.mock import patch

from rockyscience.force_lab import ForceLab


def _prediction(lab):
    result = {}
    for name in ("full", "inner"):
        values = lab.probe({"op": "predict", "set": name})
        result[name + "_fz"] = values["first_force"][2]
        result[name + "_rms_noise"] = values["rms_noise"]
    return result


class TestForceLab(unittest.TestCase):
    def test_public_study_reproduction(self):
        # Published RMS noise terms, separate from total force RMSE.
        for method, sites, full, inner in (
            ("I", [39, 21, 67, 47, 6, 58, 9, 80, 8], 0.01548021622278087, 0.010513778664058894),
            ("D", [6, 76, 74, 8, 4, 71, 58, 25, 78], 0.01495430252014195, 0.012144308566573413),
        ):
            lab = ForceLab()
            plan = lab.probe({"op": "plan", "criterion": method})
            self.assertEqual(plan["additional_sites"], sites)
            for i, site in enumerate(sites):
                self.assertEqual(lab.acquire({"site": site})["remaining"], 8-i)
            self.assertEqual(lab.probe({"op": "plan", "criterion": method})["additional_sites"], [])
            answer = _prediction(lab)
            self.assertAlmostEqual(answer["full_rms_noise"], full, places=12)
            self.assertAlmostEqual(answer["inner_rms_noise"], inner, places=12)
            self.assertTrue(lab.check(answer)["pass"])
            if method == "I":
                first = answer
            else:
                self.assertFalse(lab.check(first)["pass"])

    def test_complex_step_and_geometry_order(self):
        # Derive the forces by differentiating energy independently at all sites.
        def energy(a, b, z):
            r, s = a+b, (a-b)**2
            return (.17*r + 1.55*r**2 - .37*r**3 + 1.24*s + .52*s**2 + .21*r*z
                    + .46*s*z - .18*r*z**2 + .15*r*r*z + .55*s*z*z + .6*z**2 + .08*z**3)

        last = -1
        for index in range(81):
            if index % 9 == 0:
                lab = ForceLab()
            obs = lab.acquire({"site": index})
            self.assertGreater(obs["point"][2], last)
            last = obs["point"][2]
            for j, force in enumerate(obs["mean_force"]):
                point = obs["point"].copy()
                point[j] += 1e-20j
                self.assertAlmostEqual(force, -energy(*point).imag * 1e20, places=13)

    def test_no_unmetered_access(self):
        lab = ForceLab()
        lab.acquire({"site": 1})
        with patch("rockyscience.force_lab._measure", side_effect=AssertionError):
            self.assertNotIn("mean_force", lab.probe({"op": "geometry", "site": 0}))
            extra = lab.probe({"op": "plan", "criterion": "D"})["additional_sites"]
            self.assertEqual(len(set(extra)), 8)
            self.assertNotIn(1, extra)
            self.assertFalse(lab.check(_prediction(lab))["pass"])
            self.assertEqual(lab.describe()["sites"], [1])
            with self.assertRaises(ValueError):
                lab.acquire({"site": 1})
        for index in extra:
            lab.acquire({"site": index})
        with patch("rockyscience.force_lab._measure", side_effect=AssertionError):
            self.assertTrue(lab.check(_prediction(lab))["pass"])
            with self.assertRaises(ValueError):
                lab.acquire({"site": 0})
            self.assertEqual(lab.describe()["used"], 9)

    def test_bad_requests_and_isolation(self):
        lab = ForceLab()
        for req in (None, [], {}, {"site": True}, {"site": 2.0}, {"site": 81}, {"site": -1},
                    {"site": []}, {"site": 0, "budget": 20}):
            with self.assertRaises(ValueError):
                lab.acquire(req)
        for req in (None, {"op": "fit"}, {"op": "geometry", "site": -1}, {"op": "measure"},
                    {"op": "predict", "set": "full"}, {"op": "plan", "criterion": []},
                    {"op": "plan", "criterion": "D", "site": 0}):
            with self.assertRaises(ValueError):
                lab.probe(req)
        self.assertEqual(lab.describe()["used"], 0)
        sample = lab.acquire({"site": 42})
        before = lab.probe({"op": "fit"})
        sample["mean_force"][0] = math.nan
        lab.describe()["sites"].clear()
        self.assertEqual(before, lab.probe({"op": "fit"}))
        self.assertEqual(lab.describe()["sites"], [42])
        self.assertEqual(ForceLab().describe()["sites"], [])

    def test_example_and_answer_limits(self):
        lab = ForceLab()
        commands = ForceLab.example()
        self.assertEqual(commands[0], "lab force")
        for command in commands[1:]:
            action, raw = command.split(" ", 1)
            result = {"probe": lab.probe, "acquire": lab.acquire}[action](json.loads(raw))
            json.dumps(result, allow_nan=False)
        answer = _prediction(lab)
        rounded = {k: round(v, 6) for k, v in answer.items()}
        self.assertTrue(lab.check(rounded)["pass"])
        for k in lab.fields:
            bad = lab.check({**answer, k: answer[k] + .00001})
            self.assertFalse(bad["pass"])
            self.assertGreater(bad["absolute_errors"][k], bad["absolute_tolerance"])
        for val in (True, float("nan"), math.inf, -1, 10**1000, "0.01", None):
            with self.assertRaises(ValueError):
                lab.check({**answer, "full_rms_noise": val})
        for obj in ({}, {**answer, "amend": 1}, []):
            with self.assertRaises(ValueError):
                lab.check(obj)


if __name__ == "__main__":
    unittest.main()
