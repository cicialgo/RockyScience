"""Camera checks and exhaustive geometry tests. Pure standard library."""
import unittest
import json
from cmath import exp
from itertools import combinations

from rockyscience.diffractionlab import DiffractionLab, diagnose, camera as c

class CameraTests(unittest.TestCase):
    def test_toggle(self):
        d = DiffractionLab().probe({"op":"compare"})
        a,b = d["before"],d["after"]
        self.assertEqual(set(a["offsets"])^set(b["offsets"]),{4,7})
        self.assertEqual((a["local_rank"],b["local_rank"]),(99,101))
        self.assertEqual(a["parity_aliases"],["row stripes"])
        self.assertEqual(a["selected"]["max_difference"],0.)
        self.assertAlmostEqual(b["selected"]["max_difference"],.0485732981,places=9)

    def test_coverage_and_rank(self):
        lab = DiffractionLab()
        good = 0
        for points in combinations(range(9),6):
            d = lab.check({"offsets":list(points)})
            covered = {0,2,6,8}<=set(points)
            parity = len({(k//3%2,k%3%2) for k in points})
            self.assertEqual(d["pass"],covered and parity==3)
            self.assertEqual(d["pass"],d["local_rank"]==101)
            if not d["pass"]:
                self.assertEqual(d["selected"]["max_difference"],0.)
                self.assertGreater(d["outside"]["max_difference"],1e-4)
            good += d["pass"]
        self.assertEqual(good,8)

    def test_patterns(self):
        for plan,alias in [([0,2,3,5,6,8],"column stripes"),([0,2,4,6,8],"checkerboard")]:
            d = diagnose(plan)
            self.assertEqual(d["parity_aliases"],[alias])
            self.assertEqual(d["selected"]["max_difference"],0.)
        self.assertEqual(diagnose([0,2,6,8])["local_rank"],95)
        self.assertEqual(diagnose([0,1,2,3,4,6])["missing_corners"],[8])

    def test_camera_tangents(self):
        y,J = c.frame(c.specimen(),4,True)
        self.assertEqual(len(J),31)
        eps = 1.e-5
        for k in (0,7,14,36,44,52+7,52+14,52+36,52+44):
            def shifted(step):
                o,p = c.specimen()
                j = k%52
                scale = exp(step*(1j if k>=52 else 1))
                if j<36:
                    o[j] *= scale
                else:
                    p[j-36] *= scale
                return c.frame((o,p),4)[0]
            err = max(abs((p-m)/(2*eps)-row[k]) for p,m,row in zip(shifted(eps),shifted(-eps),J))
            self.assertLess(err,1.e-8)
        self.assertTrue(all(t>=0 for t in y))

    def test_gauge(self):
        o,p = c.specimen()
        a = [t*exp(.04+1j*(.13+.05*r-.06*s)) for t,(r,s) in zip(o,c.GRID)]
        b = [t*exp(-.04+1j*(.08-.05*r+.06*s)) for t,(r,s) in zip(p,c.PATCH)]
        for k in range(9):
            diffs = [abs(u-v) for u,v in zip(c.frame((o,p),k)[0],c.frame((a,b),k)[0])]
            self.assertLess(max(diffs),1.e-12)

    def test_replay_and_budget(self):
        lab = DiffractionLab()
        valid = {"offsets":[0,1,2,4,6,8]}
        self.assertTrue(lab.check(valid)["pass"])
        requests = [{"offset":k} for k in (0,2,4,6,7,8)]
        readings = [lab.acquire(x) for x in requests]
        self.assertEqual(lab.describe()["remaining"],0)
        with self.assertRaises(ValueError):
            lab.acquire({"offset":1})
        self.assertFalse(lab.check(valid)["pass"])
        self.assertEqual(lab.check(valid)["recorded_offsets_missing"],[7])
        other = DiffractionLab()
        self.assertEqual(readings,[other.acquire(x) for x in requests])
        clone = other.describe()
        clone["recorded"].clear()
        self.assertEqual(other.describe()["used"],6)
        self.assertEqual(json.loads(json.dumps(readings,allow_nan=False)),readings)

    def test_bad_requests(self):
        lab = DiffractionLab()
        for val in (None,True,-1,9,2.,[3],"3"):
            with self.assertRaises(ValueError):
                lab.acquire({"offset":val})
        for plan in ((),[],[1,1],[0,1,2,3,4,5,6],[True],["1"],[9],[1.0],[[1]]):
            with self.assertRaises(ValueError):
                lab.check({"offsets":plan})
        for arg in (None,{},{"offsets":[1],"op":"x"},{"op":"other"}):
            with self.assertRaises(ValueError):
                lab.probe(arg)
        self.assertEqual(lab.describe()["used"],0)
        lab.acquire({"offset":1})
        with self.assertRaises(ValueError):
            lab.acquire({"offset":1})
        self.assertEqual(lab.describe()["used"],1)


if __name__=="__main__":
    unittest.main()
