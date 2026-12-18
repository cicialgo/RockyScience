"""Finite-design, measurement-boundary and physical consistency checks."""
from __future__ import annotations

import shutil
import unittest
from unittest.mock import patch
from rockyscience import rig_lab as rig


class RigTest(unittest.TestCase):
    def test_exact_adaptive_and_fixed_counts(self):
        self.assertEqual(rig.two_step(), (-579, 886, 3))
        self.assertEqual(rig.best(range(720),range(15)), (4,9,10070))
        a, b = rig.readings(4), rig.readings(12)
        pairs = list(zip(a,b))
        self.assertEqual(sum(pairs.count(pair)==1 for pair in pairs),396)
        self.assertEqual(sum(pairs.count(pair) for pair in pairs),1270)

    def test_bare_response_is_not_informative(self):
        lab = rig.RigLab()
        for a in (0,1):
            lab.acquire({"action":a})
        for a in range(3):
            self.assertEqual(len(set(rig.readings(a))),1)
        self.assertEqual(lab.probe({"op":"candidates"})["count"],720)
        with patch.object(rig, "nonlinear") as sim:
            self.assertFalse(lab.check({"order":list(rig.ORDERS[rig.EXAMPLE]),"power":0.})["pass"])
            sim.assert_not_called()

    def test_direct_and_reduced_equations(self):
        for i in range(0,720,19):
            for a in range(15):
                p = rig.ORDERS[i]
                direct = rig.direct(p,a)
                self.assertLess(direct.imag,0)
                self.assertLess(abs(direct-rig.response(p,a)),1e-13)
                self.assertEqual(rig.quantize(direct, rig.WIDTH), rig.readings(a)[i])

    def test_two_measurements_and_no_invalid_charge(self):
        lab = rig.RigLab()
        for req in ({}, {"action":True},{"action":-1},{"action":15},{"action":0,"index":5}):
            with self.assertRaises(ValueError):
                lab.acquire(req)
        for order in ([1]*6, [0,1,2,3,4,False], "012345", [0,1,2,3,4,7]):
            with self.assertRaises(ValueError):
                lab.probe({"op":"simulate","order":order})
        self.assertEqual(lab.describe()["remaining"], 2)
        for a, remaining, count in ((3,1,4),(4,0,1)):
            self.assertEqual(lab.probe({"op":"design"})["action"],a)
            self.assertEqual(lab.acquire({"action":a})["remaining"],remaining)
            with self.assertRaises(ValueError):
                lab.acquire({"action":a})
            self.assertEqual(lab.probe({"op":"candidates"})["count"],count)
        with self.assertRaises(ValueError):
            lab.acquire({"action":1})
        with self.assertRaises(ValueError):
            lab.probe({"op":"design"})

    def test_disagreeing_integrators_fail_closed(self):
        lab = rig.RigLab()
        for a in (3,4):
            lab.acquire({"action":a})
        with patch.object(rig,"nonlinear",return_value=dict(dissipation=.2,balance_error=0,step_error=.001)):
            self.assertFalse(lab.check({"order":list(rig.ORDERS[rig.EXAMPLE]),"power":.2})["pass"])

    @unittest.skipUnless(shutil.which("cc"),"C99 compiler required")
    def test_real_power_checks(self):
        lab = rig.RigLab()
        for a in (3,4):
            lab.acquire({"action":a})
        order = lab.probe({"op":"candidates"})["first_six"][0]
        sim = lab.probe({"op":"simulate","order":order})
        self.assertLess(sim["balance_error"],1e-9)
        self.assertLess(sim["step_error"],1e-7)
        self.assertTrue(lab.check({"order":order,"power":sim["dissipation"]})["pass"])
        self.assertFalse(lab.check({"order":order,"power":sim["dissipation"]+.0001})["pass"])
        self.assertFalse(lab.check({"order":order[::-1],"power":sim["dissipation"]})["pass"])


if __name__=="__main__":
    unittest.main()
