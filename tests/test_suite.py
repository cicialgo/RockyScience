"""Unit and integration test suite for RockyScience open-source release."""
from __future__ import annotations
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rockyscience import (
    DOMAINS,
    InstrumentProbe,
    InstrumentRegistry,
    VerificationVerdict,
    make_verdict,
)
from rockyscience.boundary import strip_private_spec
from rockyscience.cli import build_demo_cases, main as cli_main

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestRockyScienceProtocolAndPacks(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = InstrumentRegistry(include_user=False)

    def test_builtin_pack_discovery(self) -> None:
        self.assertEqual(self.registry.domains(), DOMAINS)
        statuses = self.registry.status_all(REPO_ROOT)
        for dom in DOMAINS:
            self.assertIn(dom, statuses)
            if dom == "lean" and not statuses[dom].ready:
                self.assertTrue(statuses[dom].summary)
                continue
            self.assertTrue(statuses[dom].ready, f"Domain {dom} failed readiness: {statuses[dom]}")

    def test_one_way_boundary_invariants(self) -> None:
        spec = {
            "task_id": "T1",
            "domain": "phys",
            "prompt": "Public prompt",
            "public_config": {"min_bulk_gap": 0.3, "private_truth": 42, "held_out": {"secret": 99}},
            "held_out": {"secret_winding": 1},
            "reference_solution": {"mu": 1.0},
        }
        pub = strip_private_spec(spec)
        self.assertNotIn("held_out", pub)
        self.assertNotIn("reference_solution", pub)
        self.assertNotIn("private_truth", pub["public_config"])

        # Monotonic invariant: strong_pass cannot be True if public_pass is False
        with self.assertRaises(ValueError):
            VerificationVerdict(
                domain="phys",
                mode="held_out",
                public_pass=False,
                strong_pass=True,
                metrics={},
                summary="invalid",
            )

        # Public mode never grants strong_pass
        v_pub = make_verdict(domain="phys", mode="public", public_pass=True, strong_pass=True)
        self.assertTrue(v_pub.public_pass)
        self.assertFalse(v_pub.strong_pass)
        self.assertEqual(v_pub.badge, "green·weak")

    def test_four_domain_false_green_interception(self) -> None:
        for case in build_demo_cases():
            spec = case["spec"]
            dom = spec["domain"]
            v_pub = self.registry.verify(case["valid"], spec, mode="public")
            v_held = self.registry.verify(case["valid"], spec, mode="held_out")
            fg_pub = self.registry.verify(case["false_green"], spec, mode="public")
            fg_held = self.registry.verify(case["false_green"], spec, mode="held_out")

            if dom == "lean" and v_held.evidence_tier == "unavailable":
                self.assertFalse(self.registry.adapter("lean").status(REPO_ROOT).ready)
                self.assertFalse(v_held.strong_pass or fg_held.is_false_green)
                with self.subTest(domain=dom):
                    self.skipTest("Sandboxed Lean runtime unavailable")
                continue
            self.assertTrue(v_pub.public_pass, case["task_id"])
            self.assertTrue(v_held.strong_pass, f"{case['task_id']} valid held_out failed: {v_held.summary}")
            self.assertEqual(v_pub.badge, "green·weak")
            self.assertEqual(v_held.badge, "green·strong")
            self.assertEqual(fg_held.badge, "false_green")
            self.assertTrue(fg_pub.public_pass, f"{case['task_id']} control should pass public gate")
            self.assertFalse(fg_held.strong_pass, f"{case['task_id']} control must fail held-out gate")
            self.assertTrue(fg_held.is_false_green, f"{case['task_id']} control must be flagged is_false_green")

    def test_compiled_c99_physics_and_chemistry_probes(self) -> None:
        # 171,828-condition multilayer Airy optics probe with reverse-mode gradient
        layers = [78.0, 51.0] * 12
        opt = self.registry.probe("phys", {"op": "optics_171k", "layers_nm": layers, "grad": True})
        self.assertEqual(opt["continuum_points"], 171828)
        self.assertEqual(len(opt["smooth_max_gradient"]), 24)
        self.assertGreater(opt["peak_loss"], 0.0)
        kp = self.registry.probe("phys", {"op": "kitaev_pairs"})
        self.assertEqual(kp["count"], 34)
        self.assertEqual(kp["backend"], "c99")
        self.assertTrue(kp["boundary_sign_reversed"])
        self.assertLess(kp["max_bulk_spectrum_diff"], 1e-11)

        # 16-atom Au8Cu8 Gupta/EAM C99 L-BFGS relaxation + 48x48 Eckart normal modes
        coords48 = []
        for ix in range(2):
            for iy in range(2):
                for iz in range(4):
                    coords48.extend([2.65 * ix + 0.05 * iz, 2.65 * iy - 0.04 * ix, 2.58 * iz])
        model = {
            "species": [0] * 8 + [1] * 8,
            "masses": [196.96657] * 8 + [63.546] * 8,
            "gupta": {
                "00": {"A": 0.2061, "p": 10.229, "xi": 1.790, "q": 4.036, "r0": 2.884},
                "01": {"A": 0.1554, "p": 10.612, "xi": 1.560, "q": 3.605, "r0": 2.715},
                "10": {"A": 0.1554, "p": 10.612, "xi": 1.560, "q": 3.605, "r0": 2.715},
                "11": {"A": 0.0855, "p": 10.960, "xi": 1.224, "q": 2.278, "r0": 2.556},
            },
        }
        chem = self.registry.probe("mlff", {"op": "gupta_relax_modes", "model": model, "coords48": coords48, "steps": 120})
        self.assertLess(chem["E_min_eV"], 0.0)
        self.assertEqual(len(chem["lowest_6_eckart_eigenvalues"]), 6)

    def test_mlff_i_optimal_beats_d_optimal_on_target_risk(self) -> None:
        pool = [[(-0.9 + 1.8 * k / 19.0) ** p for p in (1, 2, 3)] + [3.2 * math.sin(2.3 * k)] for k in range(20)]
        target_cov = [[1.0, 0.0, 0.3, 0.0], [0.0, 1.6, 0.0, 0.0], [0.3, 0.0, 2.2, 0.0], [0.0, 0.0, 0.0, 0.001]]
        d_res = self.registry.probe("mlff", {"op": "i_optimal_select", "pool_features": pool, "target_cov": target_cov, "budget": 5, "criterion": "d_optimal"})
        i_res = self.registry.probe("mlff", {"op": "i_optimal_select", "pool_features": pool, "target_cov": target_cov, "budget": 5, "criterion": "i_optimal"})
        self.assertLess(i_res["target_integrated_variance"], d_res["target_integrated_variance"])

    def test_custom_user_pack_discovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdir = Path(tmp) / "custom_thermal"
            pdir.mkdir()
            (pdir / "pack.toml").write_text(
                '[pack]\nname = "custom_thermal"\ndomain = "therm"\ntitle = "Custom Pack"\nentrypoint = "instrument.py:ThermalAdapter"\n',
                encoding="utf-8",
            )
            (pdir / "instrument.py").write_text(
                "from rockyscience import InstrumentProbe, make_verdict\n"
                "class ThermalAdapter:\n"
                "    domain = 'therm'\n"
                "    def status(self, ws): return InstrumentProbe('therm', True, ('fourier',), 'ok')\n"
                "    def probe(self, req, history=()): return {'flux': req['a'] ** 1.5}\n"
                "    def verify(self, sub, spec, *, mode='public'):\n"
                "        ok = abs(sub['flux'] - 8.0) < 1e-6\n"
                "        return make_verdict(domain='therm', mode=mode, public_pass=ok, strong_pass=ok)\n",
                encoding="utf-8",
            )
            reg = InstrumentRegistry(user_dir=tmp)
            self.assertIn("therm", reg.domains())
            self.assertAlmostEqual(reg.probe("therm", {"a": 4.0})["flux"], 8.0)
            v = reg.verify({"flux": 8.0}, {"domain": "therm"}, mode="held_out")
            self.assertTrue(v.strong_pass)

    def test_public_rockybench80_manifest_has_zero_private_leaks(self) -> None:
        manifest_path = REPO_ROOT / "benchmarks/rockybench80_public/tasks.json"
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(data["count"], 80)
        self.assertEqual(data["total_budget"], 350)
        raw = manifest_path.read_text(encoding="utf-8")
        for forbidden in ("private_truth", "reference_solution", "control_solution"):
            self.assertNotIn(forbidden, raw)

    def test_cli_entrypoints(self) -> None:
        voi = self.registry.probe("scholar", {"op": "voi_correlated_sources"})
        self.assertTrue(voi["posteriors_identical"])
        self.assertNotEqual(voi["net0_optimal_next_source"], voi["net1_optimal_next_source"])
        # Exercise discovery without importing the machine owner's local plugins.
        with tempfile.TemporaryDirectory() as home, patch.dict("os.environ", ROCKYSCIENCE_HOME=home):
            self.assertEqual(cli_main(["packs"]), 0)
        self.assertEqual(cli_main(["quickstart"]), 0)


if __name__ == "__main__":
    unittest.main()
