from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
import math
from pathlib import Path
import shutil
import unittest
from rockyscience import InstrumentRegistry

spec = spec_from_file_location("fixture", Path(__file__).resolve().parents[1]/"examples/06_force_fit.py")
example = module_from_spec(spec)
spec.loader.exec_module(example)


@unittest.skipUnless(shutil.which("cc"), "Local C99 required")
class TestForces(unittest.TestCase):
    def setUp(self):
        self.reg = InstrumentRegistry(include_user=False)
        self.m,self.x,self.y = example.fixture()
        self.coef = [.045,-.03,.07]

    def forces(self,params,pos):
        return self.reg.probe("mlff",dict(op="gupta_eval",model=params,coords48=pos))["forces48_eV_A"]

    def fit(self,params,positions):
        target = example.apply_fit(params,self.coef)
        data = [dict(coords48=p,forces48_eV_A=self.forces(target,p)) for p in positions]
        return self.reg.probe("mlff",dict(op="gupta_force_fit",model=params,samples=data))

    def test_identifies_and_generalizes(self):
        original=deepcopy(self.m)
        result=self.fit(self.m,[self.x])
        self.assertEqual(result["force_components"],48)
        self.assertLess(result["fit_rmse_eV_A"],1e-11)
        expected=self.forces(example.apply_fit(self.m,self.coef),self.y)
        actual=self.forces(example.apply_fit(self.m,result["amplitudes_eV"]),self.y)
        self.assertTrue(all(abs(u-v)<1e-11 for u,v in zip(expected,actual)))
        self.assertEqual(self.m,original)

    def test_many_positions_permuted(self):
        r=self.fit(self.m,[self.x,self.y])
        s=self.fit(self.m,[self.y,self.x])
        self.assertEqual(s["force_components"],96)
        for x,y,z in zip(self.coef,r["amplitudes_eV"],s["amplitudes_eV"]):
            self.assertAlmostEqual(x,y,places=11)
            self.assertAlmostEqual(x,z,places=11)

    def test_missing_pair_channel(self):
        self.m["species"]=[0]*16
        with self.assertRaisesRegex(ValueError,"Insufficient information"):
            self.fit(self.m,[self.x])

    def test_invalid_samples(self):
        for patches in (dict(samples=[]),dict(samples=[{}]),dict(samples=[{}]*17),
                        dict(samples=[dict(coords48=self.x,forces48_eV_A=[math.inf]*48)]),
                        dict(samples=[dict(coords48=self.x,forces48_eV_A=[0.]*48)],
                             model=example.apply_fit(self.m,self.coef))):
            data=dict(op="gupta_force_fit",model=self.m)
            data.update(patches)
            with self.assertRaises(ValueError):
                self.reg.probe("mlff",data)


if __name__=="__main__":
    unittest.main()
