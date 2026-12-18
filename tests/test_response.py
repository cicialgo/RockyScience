"""Independent identities and input guards for two analytic chemistry instruments."""
from copy import deepcopy
import math
import unittest

from rockyscience import InstrumentRegistry


class ResponseTest(unittest.TestCase):
    def setUp(self):
        self.run_probe = InstrumentRegistry(include_user=False).probe
        self.cluster = dict(op="qeq_response", coords=[[0,0,0],[1,.1,0],[0,2,0],[.2,.7,1]],
                            chi=[0,1,-1,.5], hardness=[4,5,6,7], softening=.4, field=[.3,-.1,.2])
        self.stationary = dict(op="langer_rate", well=[[4,0],[0,2]], saddle=[[-2,0],[0,1]],
                               mobility=[[1,0],[0,1]], barrier=1, kbt=.1)

    def probe(self, data):
        return self.run_probe("mlff", data)

    def test_dimer_exact(self):
        pair = dict(op="qeq_response", coords=[[0,0,0],[1,0,0]], chi=[0,1], hardness=[3,3],
                    softening=1, field=[0,0,0])
        out = self.probe(pair)
        q = 1/(2*(3-1/math.sqrt(2)))
        self.assertAlmostEqual(out["charges"][0], q, places=14)
        self.assertAlmostEqual(out["energy"], -q/2, places=14)
        self.assertAlmostEqual(out["polarizability"][0][0], q, places=14)
        self.assertEqual(out["polarizability"][1], [0,0,0])
        self.assertAlmostEqual(out["forces"][0][0], q*q/2**1.5)

    def test_full_energy_and_stationarity(self):
        r = self.cluster
        o = self.probe(r)
        q = o["charges"]
        self.assertAlmostEqual(sum(q), 0, places=14)
        energy, potentials = 0., []
        for i, x in enumerate(r["coords"]):
            lin = r["chi"][i] - sum(a*b for a,b in zip(x, r["field"]))
            hx = r["hardness"][i]*q[i]
            for j, y in enumerate(r["coords"]):
                if j != i:
                    hx += q[j] / math.sqrt(sum((u-v)**2 for u,v in zip(x,y)) + r["softening"]**2)
            potentials.append(lin + hx)
            energy += q[i]*(lin+hx/2)
        self.assertLess(max(potentials)-min(potentials), 1e-13)
        self.assertAlmostEqual(o["energy"], energy, places=14)
        self.assertLess(max(map(abs, o["net_force"])), 1e-13)

    def test_force_and_response_finite_differences(self):
        h = 1e-5
        base = self.probe(self.cluster)
        for axis in range(3):
            lo, hi = deepcopy(self.cluster), deepcopy(self.cluster)
            lo["field"][axis] -= h
            hi["field"][axis] += h
            m, p = self.probe(lo), self.probe(hi)
            self.assertAlmostEqual(-(p["energy"]-m["energy"])/(2*h), base["dipole"][axis], delta=1e-9)
            for j in range(3):
                self.assertAlmostEqual((p["dipole"][j]-m["dipole"][j])/(2*h),
                                       base["polarizability"][j][axis], delta=1e-9)
            for i in range(4):
                lo, hi = deepcopy(self.cluster), deepcopy(self.cluster)
                lo["coords"][i][axis] -= h
                hi["coords"][i][axis] += h
                self.assertAlmostEqual((self.probe(lo)["energy"]-self.probe(hi)["energy"])/(2*h),
                                       base["forces"][i][axis], delta=1e-9)
        self.assertEqual(self.probe(dict(self.cluster, field=[0,0,0]))["dipole"], base["permanent_dipole"])

    def test_origin_and_label_invariance(self):
        base = self.probe(self.cluster)
        shifted = dict(self.cluster, coords=[[x+10,y-20,z+6] for x,y,z in self.cluster["coords"]])
        shifted["chi"] = [v+23 for v in shifted["chi"]]
        for key in ("chi", "coords", "hardness"):
            shifted[key] = shifted[key][::-1]
        o = self.probe(shifted)
        self.assertAlmostEqual(base["energy"], o["energy"], places=12)
        for a, b in zip(base["charges"], reversed(o["charges"])):
            self.assertAlmostEqual(a, b, places=12)
        for a, b in zip(base["dipole"], o["dipole"]):
            self.assertAlmostEqual(a, b, places=12)

    def test_charge_guard(self):
        for mod in (dict(hardness=[.01]*4),
                    dict(coords=[[0,0,0],[1,0,0]], chi=[0,1], softening=1, hardness=[.7071067811905475]*2), dict(softening=0), dict(chi=[0,0,True,4]),
                    dict(coords=[[0]*3]*65), dict(field=[math.inf]*3), dict(field=[None]*3),
                    dict(extra=1), dict(coords=[[0]*3]*4, hardness=[2.5]*4)):
            with self.subTest(mod=mod), self.assertRaises(ValueError):
                self.probe(dict(self.cluster, **mod))

    def test_exact_saddle_and_rotation(self):
        diag = self.probe(self.stationary)
        self.assertAlmostEqual(diag["rate"], 2*math.exp(-10)/math.pi)
        self.assertEqual(diag["saddle_eigenvalues"], [-2., 1.])
        perturbed = self.probe(dict(self.stationary, mobility=[[2,.5],[.5,1]]))
        # Diagonalize -M H_s using trace 3 and determinant -3.5.
        self.assertAlmostEqual(perturbed["growth_rate"], (3+math.sqrt(23))/2)
        rotated = self.probe(dict(self.stationary, well=[[3,1],[1,3]],
                                  saddle=[[-.5,-1.5],[-1.5,-.5]], mobility=[[1,.5],[.5,2]]))
        self.assertAlmostEqual(rotated["rate"], perturbed["rate"], places=13)

    def test_log_rate_underflow(self):
        v = self.probe(dict(self.stationary, kbt=.0001))
        self.assertTrue(v["underflow"])
        self.assertEqual(v["rate"], 0.)
        self.assertAlmostEqual(v["log_rate"], -10000+math.log(2/math.pi))

    def test_invalid_curvature(self):
        for mod in (dict(mobility=[[1,2],[2,1]]), dict(well=[[1,0],[0,0]]),
                    dict(well=[[-1,0],[0,-2]]), dict(saddle=[[1,0],[0,1]]),
                    dict(mobility=[[1,1],[0,1]]), dict(saddle=[[-1,0],[0,1e-13]]),
                    dict(well=[[1.43,1.5360664048028652],[1.5360664048028652,1.65]]), dict(barrier=-1), dict(kbt=True), dict(kbt=0), dict(units="unsupported")):
            with self.subTest(mod=mod), self.assertRaises(ValueError):
                self.probe(dict(self.stationary, **mod))


if __name__ == "__main__":
    unittest.main()
