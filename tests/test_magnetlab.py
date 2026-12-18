"""Offline magnetic experiment checks for both standalone and integrated layouts."""
from contextlib import redirect_stdout
from io import StringIO
from itertools import combinations, product
import json
import math
import unittest
from unittest.mock import patch

if __package__ in ("magnetlab", "rockyscience.magnetlab"):
    from . import MagnetLab, design, moments, verify
    from .__main__ import main
else:
    from rockyscience.magnetlab import MagnetLab, design, moments, verify
    from rockyscience.magnetlab.__main__ import main


class MagnetTests(unittest.TestCase):
    def test_thermal_law_against_direct_sum(self):
        pair = [2, 5]
        for d in (0, 4, 15):
            rows = []
            h = [.55*math.sin(1.7*(d+1)*(j+1)) + .30*math.cos(.41*(d+3)*(2*j+1))
                 for j in range(8)]
            for s in product((-1, 1), repeat=8):
                w = math.exp(sum(s[j]*(h[j] + (-.53 if j in pair else .71)*s[(j+1) % 8])
                                 for j in range(8)))
                value = sum(math.cos(.93*(d+2)*(j+3))*s[j] for j in range(8))
                rows.append((w, value))
            z = sum(w for w, _ in rows)
            mean = sum(w*v for w, v in rows) / z
            result = moments(pair, d)
            self.assertAlmostEqual(result["mean"], mean, places=11)
            self.assertAlmostEqual(result["variance"], sum(w*v*v for w, v in rows)/z - mean**2,
                                   places=11)
            self.assertAlmostEqual(sum(moments(p, d)["contrast"]
                                       for p in combinations(range(8), 2)), 0, places=11)

    def test_all_detector_worlds_without_using_the_replay_engine(self):
        policy = design()
        self.assertEqual(len(policy), 364)
        reached = {}
        counts = {}
        for pair in combinations(range(8), 2):
            word = [moments(pair, d)["nominal"] for d in range(16)]
            for case in range(33):
                digits = word[:]
                if case:
                    d, offset = divmod(case-1, 2)
                    digits[d] = (digits[d]+1+offset) % 3
                used = set()
                node = 0
                while node < len(policy) and policy[node] != ".":
                    d = int(policy[node], 16)
                    self.assertNotIn(d, used)
                    used.add(d)
                    node = 3*node+1+digits[d]
                self.assertLessEqual(len(used), 6)
                self.assertEqual(reached.setdefault(node, pair), pair)
                counts[len(used)] = counts.get(len(used), 0) + 1
        result = verify(policy)
        self.assertEqual(result["worlds"], 28*33)
        self.assertEqual(result["stopping_counts"], counts)
        self.assertTrue(result["robust"] and result["within_budget"])

    def test_custom_specimen_step_and_replay(self):
        for shift in (1, 2):
            lab = MagnetLab()
            first = lab.probe({"op": "next"})["next"]
            sample = dict(pair=[3, 6], fault=[first, shift])
            preview = lab.probe(dict(op="walk", **sample))
            self.assertEqual(lab.probe({"op": "state"})["trace"], [])
            for i, (d, b) in enumerate(preview["trace"]):
                choice = lab.acquire(dict(sample, scan="auto") if i == 0 else {"policy": design()})
                self.assertEqual((choice["scan"], choice["digit"]), (d, b))
            self.assertTrue(lab.probe({"op":"next"})["stopped"])
            self.assertEqual(lab.probe({"op":"state"})["possible"], [[3, 6]])
            self.assertTrue(lab.check({"policy": "auto", "pair": [3, 6]})["pass"])
            self.assertFalse(lab.check({"policy": "auto", "pair": [3, 7]})["pass"])
            with self.assertRaises(ValueError):
                lab.acquire({"scan": "auto"})

    def test_one_successful_path_is_insufficient(self):
        fixed = list(range(6))
        lab = MagnetLab()
        sample = next(list(pair) for pair in combinations(range(8), 2)
                      if len(lab.probe(dict(op="walk", pair=pair, policy=fixed))["possible"]) == 1)
        for i, d in enumerate(fixed):
            lab.acquire(dict(scan=d, pair=sample) if not i else dict(scan=d))
        self.assertEqual(lab.probe({"op": "state"})["possible"], [sample])
        report = lab.check({"policy": fixed, "pair": sample})
        self.assertFalse(report["pass"])
        witness = report["collision"]
        for case in witness["worlds"]:
            preview = lab.probe(dict(op="walk", policy=fixed, **case))
            self.assertEqual(preview["trace"], witness["trace"])
        full = verify(list(range(16)))
        self.assertTrue(full["robust"])
        self.assertFalse(full["within_budget"])
        with self.assertRaises(ValueError):
            lab.acquire({"scan": 15})

    def test_unreachable_and_reachable_branches(self):
        policy = design()
        bad = policy[0]*364
        with self.assertRaises(ValueError):
            verify(bad)
        self.assertFalse(verify("."*364)["robust"])
        # Descendants of a stopping root are unreachable, even if they repeat.
        self.assertEqual(verify("." + bad[1:]), verify("."*364))
        self.assertFalse(MagnetLab().check({"pair": [0, 1], "policy": policy})["pass"])

    def test_errors_do_not_change_state(self):
        lab = MagnetLab()
        for obj in (None, {}, {"scan":True}, {"scan":-1}, {"scan":16}, {"scan":1, "pair":[2,2]},
                    {"scan":2, "fault":[1,0]}, {"scan":"auto", "policy":"auto"},
                    {"scan":1, "pair":[True,2]}, {"scan":2, "fault":[0,True]}):
            with self.assertRaises(ValueError):
                lab.acquire(obj)
        self.assertEqual(lab.probe({"op":"state"})["trace"], [])
        lab.acquire({"scan": 2, "pair": [2, 5]})
        prior = lab.probe({"op":"state"})
        for obj in ({"scan":2}, {"scan":3, "pair":[3,4]}, {"scan":3,"fault":None},
                    {"policy":[0,1]}, {"scan":1, "extra":"bad"}):
            with self.assertRaises(ValueError):
                lab.acquire(obj)
        for code in (None, "", "../src", "g"*364, [0,0], [False], [16], [], {}, [0]*17):
            with self.assertRaises(ValueError):
                verify(code)
        self.assertEqual(prior, lab.probe({"op":"state"}))

    def test_terminal_example_and_recovery(self):
        sample = MagnetLab.example() + ["replay"]
        for bad in ([], ['acquire {"scan":0,"scan":1}', 'probe {"scan":NaN}', "x"*70000]):
            out = StringIO()
            script = "\n".join(bad + sample + ["quit"])+"\n"
            with patch("sys.stdin", StringIO(script)), redirect_stdout(out):
                self.assertEqual(main(), int(bool(bad)))
            rows = [json.loads(line) for line in out.getvalue().splitlines() if line.startswith("{")]
            self.assertTrue(rows[-2]["pass"] and rows[-1]["identical"])
            self.assertEqual(out.getvalue().count("Invalid request"), len(bad))


if __name__ == "__main__":
    unittest.main()
