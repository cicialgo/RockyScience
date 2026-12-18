"""Smoke the same commands used in the public quickstart."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from rockyscience.observability import interactive
from rockyscience.uncertainty import interactive as interval


class RobustExamples(unittest.TestCase):
    def test_terminal(self):
        steps = ["bound low 2", "bound both 1", "bound both 2", "bound both 2 1=7",
                 "design PF04", "design PI04", "design PE04", "design PR04",
                 'design PR04 {"forward":[0.23,[0.5]]}', "quit"]
        p = subprocess.run([sys.executable, "-SB", "-m", "rockyscience", "tui"],
                           cwd=Path(__file__).resolve().parents[1], input="\n".join(steps)+"\n",
                           text=True, capture_output=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr+p.stdout)
        self.assertIn("radius_now", p.stdout)
        self.assertIn("unmeasured_harmonics", p.stdout)
        self.assertEqual(p.stdout.count("simulated design only"), 4)
        self.assertIn("signal", p.stdout)

    def test_current(self):
        self.assertEqual([interval(f"both {i}")["radius"] for i in range(3)], [5,3,0])
        self.assertEqual([interval(f"low {i}")["radius"] for i in range(7)], [5]*7)
        sample = interval("both 2 1=7")
        self.assertEqual(sample["remaining"], 1)
        self.assertEqual(sample["next"], 3)
        self.assertEqual(interval("both 2 1=7 3=9")["span"], [11,11])

    def test_four_forward_models(self):
        def sim(i,*args):
            return json.loads(interactive(i+" "+json.dumps({"forward":args})))
        self.assertIn(sim("PF04", 0, 0, 0),range(1,64))
        self.assertEqual(len(sim("PI04",0,0,490,[None],0.36)["rows"][0]),25)
        self.assertAlmostEqual(sum(sim("PE04",.22,-.65,.30)[0]),1,places=12)
        self.assertEqual(sim("PR04",.23,[.5])["signal"],1.)

    def test_api_validation(self):
        for q in ('PR04 {"forward":[0.2,[]]}','PF04 {"forward":[true,0,1]}',
                  'PE04 {"forward":[]}','PE04 {"forward":[0,1,2],"queries":[]}',
                  'PI04 {"queries":[{"orbit":0,"band":470}]}','PC03 {"forward":[]}'):
            with self.subTest(q=q), self.assertRaises(ValueError):
                interactive(q)

    def test_preview_profiles(self):
        for i,field in [("PF04","distinct_profiles"),("PI04","flux_rank_by_rotation"),
                        ("PE04","mass_gain"),("PR04","unmeasured_harmonics")]:
            with self.subTest(i=i):
                lines=interactive(i).splitlines()
                self.assertIn(field,json.loads(lines[-1]))
                self.assertIn("simulate(",interactive(i+" help"))
