"""The numerical packs must distinguish rejected work from unavailable evidence."""
from copy import deepcopy
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from rockyscience import InstrumentRegistry
from rockyscience._native import compile_kernel, kernel_rows
from rockyscience.cli import build_demo_cases
from rockyscience.packs.chemistry_mlff.instrument import ChemistryInstrumentAdapter
from rockyscience.packs.physics_sim.instrument import PhysicsInstrumentAdapter
from rockyscience.packs.social_evidence.instrument import SocialEvidenceAdapter


class NumericBoundaries(unittest.TestCase):
    def setUp(self):
        self.registry = InstrumentRegistry(include_user=False)
        self.cases = {case["spec"]["domain"]: case for case in build_demo_cases(self.registry)}

    def check_pair(self, spec, submission):
        public = self.registry.verify(submission, spec)
        private = self.registry.verify(submission, spec, mode="held_out")
        self.assertEqual(public.public_pass, private.public_pass)
        self.assertFalse(public.strong_pass)
        self.assertFalse(public.is_false_green)
        for verdict in (public, private):
            json.dumps(verdict.to_dict(), allow_nan=False)
        return public, private

    def check_unavailable(self, spec, submission):
        public, private = self.check_pair(spec, submission)
        self.assertTrue(public.public_pass)
        self.assertEqual(private.evidence_tier, "unavailable")
        self.assertFalse(private.strong_pass)
        self.assertFalse(private.is_false_green)

    def test_examples_and_mode_validation(self):
        for domain in ("phys", "mlff", "scholar"):
            case = self.cases[domain]
            with self.subTest(domain=domain):
                self.assertTrue(self.check_pair(case["spec"], case["valid"])[1].strong_pass)
                self.assertTrue(self.check_pair(case["spec"], case["false_green"])[1].is_false_green)
                with self.assertRaises(ValueError):
                    self.registry.adapter(domain).verify(case["valid"], case["spec"], mode="private")

    def test_invalid_numbers_cannot_pass(self):
        for bad in (math.nan, math.inf, -math.inf, True, "1.0"):
            for dom, field in (("phys", "mu"), ("mlff", "nonconservative_leak"), ("scholar", "ci_low")):
                case = self.cases[dom]
                with self.subTest(domain=dom, value=bad):
                    submission = dict(case["valid"], **{field: bad})
                    self.assertFalse(self.check_pair(case["spec"], submission)[0].public_pass)

    def test_kitaev_binds_parameters_and_detects_gap_between_samples(self):
        case = self.cases["phys"]
        for key in ("t", "delta"):
            self.assertFalse(self.check_pair(case["spec"], dict(case["valid"], **{key: 3}))[0].public_pass)
        spec = {"domain": "phys", "public_config": {
            "task_type": "kitaev_topological", "delta": 0, "min_bulk_gap": 1e-5}}
        self.assertFalse(self.check_pair(spec, {"mu": 0.29})[0].public_pass)
        spec["public_config"]["task_type"] = "unknown"
        self.assertFalse(self.check_pair(spec, case["valid"])[1].strong_pass)

    def test_optics_needs_threshold_and_real_matching_measurement(self):
        spec = {"domain": "phys", "public_config": {"task_type": "optics_171k", "public_nominal_cap": 1}}
        submitted = {"layers_nm": [77, 51]*12}
        self.check_unavailable(spec, submitted)
        spec["held_out"] = {"max_continuum_peak": 1}
        pack = self.registry.adapter("phys")
        with patch.object(pack, "_eval_optics_171k", side_effect=RuntimeError("missing compiler")):
            self.check_unavailable(spec, submitted)
        with patch.object(pack, "_eval_optics_171k", return_value={
                "nominal_R_450nm": 0, "nominal_1mR_640nm": 0, "peak_loss": 0}):
            self.check_unavailable(spec, submitted)

    @unittest.skipUnless(shutil.which("cc"), "Requires a local C99 compiler")
    def test_native_optics_matches_independent_nominal_values(self):
        spec = {"domain": "phys", "public_config": {"task_type": "optics_171k", "public_nominal_cap": 1},
                "held_out": {"max_continuum_peak": 1}}
        submission = {"layers_nm": [77, 51]*12}
        self.assertTrue(self.check_pair(spec, submission)[1].strong_pass)
        spec["held_out"]["max_continuum_peak"] = .1
        self.assertTrue(self.check_pair(spec, submission)[1].is_false_green)

    def test_force_calibration_is_public_and_has_no_default_oracle(self):
        case = self.cases["mlff"]
        spec = case["spec"]
        spec["held_out"]["true_coeffs"] = [9.1234567, 0, 0, 0]
        public, private = self.check_pair(spec, case["valid"])
        self.assertTrue(public.public_pass)
        self.assertEqual(public.metrics["low_temp_force_rmse"], private.metrics["low_temp_force_rmse"])
        self.assertTrue(private.is_false_green)
        self.assertNotIn("9.1234567", json.dumps(private.to_dict()))
        for field in ("true_coeffs", "max_high_temp_rmse", "max_nve_drift"):
            missing = deepcopy(spec)
            del missing["held_out"][field]
            self.check_unavailable(missing, case["valid"])
        spec["held_out"]["true_coeffs"][0] = math.nan
        self.check_unavailable(spec, case["valid"])
        audit = self.registry.probe("mlff", {"op": "nve_verlet_audit", "coeffs": [1, 0, 0, 0]})
        self.assertIsNone(audit["low_temp_force_rmse"])
        self.assertIsNone(audit["high_temp_force_rmse"])
        self.assertGreater(audit["max_nve_energy_drift"], 0)

    def test_conservative_force_gate_cannot_be_waived_by_drift_cap(self):
        case = self.cases["mlff"]
        case["spec"]["held_out"]["max_nve_drift"] = 1e6
        submission = dict(case["valid"], nonconservative_leak=.005)
        self.assertTrue(self.check_pair(case["spec"], submission)[1].is_false_green)

    def test_scholar_requires_replay_and_redacts_label(self):
        case = self.cases["scholar"]
        spec = case["spec"]
        for section, key in (("held_out", "true_tau"), ("held_out", "max_tau_error"),
                             ("public_config", "samples"), ("public_config", "donut_radius")):
            changed = deepcopy(spec)
            del changed[section][key]
            self.check_unavailable(changed, case["valid"])
        changed = deepcopy(spec)
        changed["public_config"]["samples"] = [{"x": .2, "y": 1}]*10
        self.check_unavailable(changed, case["valid"])
        changed = deepcopy(spec)
        for row in changed["public_config"]["samples"]:
            if row["x"] > 0:
                row["y"] += .3
        self.assertTrue(self.check_pair(changed, case["valid"])[1].is_false_green)
        spec["held_out"]["true_tau"] = 1.527391
        for name in ("valid", "false_green"):
            result = self.check_pair(spec, case[name])[1]
            text = json.dumps(result.to_dict())
            self.assertNotIn("1.527391", text)
            self.assertNotIn("tau_error", text)
        self.assertTrue(self.check_pair(spec, case["valid"])[1].strong_pass)

    def test_citations_and_interval_require_an_actual_pool(self):
        case = self.cases["scholar"]
        first = case["valid"]["evidence_ids"][0]
        for bad in ([], [first, first], ["unlisted"], first):
            self.assertFalse(self.check_pair(case["spec"], dict(case["valid"], evidence_ids=bad))[0].public_pass)
        incomplete = dict(case["valid"])
        del incomplete["tau_hat"]
        self.assertFalse(self.check_pair(case["spec"], incomplete)[0].public_pass)
        case["spec"]["public_config"]["pool_ids"] = []
        self.assertFalse(self.check_pair(case["spec"], case["valid"])[0].public_pass)

    def test_invalid_probe_inputs_are_rejected_before_compiling(self):
        cases = [
            (PhysicsInstrumentAdapter(), dict(op="duffing_rk4", masses=[1]*6, dampings=[.1]*6,
                                             stiffnesses=[1]*6, loads=[0]*6, gamma=.1, omega=1, F0=1, link_b=6)),
            (PhysicsInstrumentAdapter(), dict(op="eit_network", conductances180=[1]*180, boundary_currents=[[1]*36])),
            (PhysicsInstrumentAdapter(), dict(op="optics_171k", layers_nm=[math.nan]*24)),
            (ChemistryInstrumentAdapter(), dict(op="gupta_eval", model={"species": [2]*16}, coords48=[1]*48)),
            (ChemistryInstrumentAdapter(), dict(op="i_optimal_select", pool_features=[[1]], target_cov=[[-1]])),
            (ChemistryInstrumentAdapter(), dict(op="i_optimal_select", pool_features=[[1]], target_cov=[[math.inf]])),
            (SocialEvidenceAdapter(), dict(op="multi_slot_early_stop", papers=[dict(paper_id="a", visible_winners=0, unread_passages=-1)])),
        ]
        with patch("subprocess.run", side_effect=AssertionError("Invalid request reached the compiler")):
            for adapter, req in cases:
                with self.subTest(op=req["op"]), self.assertRaises(ValueError):
                    adapter.probe(req)

    @unittest.skipUnless(shutil.which("cc"), "Requires a local C99 compiler")
    def test_gupta_energy_gradient_and_permutation_symmetry(self):
        coords = [v for i in range(16) for v in (2.65*(i % 2), 2.52*((i//2) % 2), 2.6*(i//4))]
        model = {"species": [0, 1]*8, "masses": [197, 64]*8,
                 "gupta": {k: dict(A=a, p=10, xi=1.5, q=3, r0=2.7)
                           for k, a in zip(("00", "01", "10", "11"), (.2, .15, .15, .1))},
                 "delta": [dict(c=.05, rc=2.4, w=.3)]*3}

        def evaluate(points):
            return self.registry.probe("mlff", dict(op="gupta_eval", model=model, coords48=points))

        result = evaluate(coords)
        force = result["forces48_eV_A"]
        for axis in range(3):
            self.assertAlmostEqual(math.fsum(force[axis::3]), 0, places=10)
        step = 1e-5
        plus, minus = coords[:], coords[:]
        plus[0] += step
        minus[0] -= step
        fd = (evaluate(minus)["energy_eV"] - evaluate(plus)["energy_eV"])/(2*step)
        self.assertAlmostEqual(force[0], fd, places=6)
        for field in ("species", "masses"):
            model[field].reverse()
        reverse = [v for i in range(45, -1, -3) for v in coords[i:i+3]]
        self.assertAlmostEqual(evaluate(reverse)["energy_eV"], result["energy_eV"], places=10)
        with self.assertRaises(ValueError):
            evaluate([0]*48)
        model["gupta"]["01"]["q"] += .01
        with self.assertRaises(ValueError):
            evaluate(reverse)

    def test_invalid_budgets_cannot_be_silently_clamped(self):
        for budget in (0, -1, 1.5, True, 7):
            requests = [
                ("mlff", dict(op="i_optimal_select", pool_features=[[1]], target_cov=[[1]], budget=budget)),
                ("phys", dict(op="optics_polish", layers_nm=[50]*24, budgets=budget)),
            ]
            if budget != 7:
                requests.append(("mlff", dict(op="nve_verlet_audit", coeffs=[1, 0, 0, 0], n_steps=budget)))
            for domain, request in requests:
                with self.subTest(op=request["op"], budget=budget), self.assertRaises(ValueError):
                    self.registry.probe(domain, request)

    def test_early_stop_cannot_certify_violated_upper_bound(self):
        req = {"op": "rerank_early_stop", "batch_size": 1, "top_k": 1, "candidates": [
            {"id": "x", "proxy_score": .9, "exact_score": .85, "uncertainty_bound": .1},
            {"id": "y", "proxy_score": .1, "exact_score": .97, "uncertainty_bound": .1}]}
        with self.assertRaises(ValueError):
            self.registry.probe("scholar", req)
        req["candidates"][1]["exact_score"] = .15
        self.assertTrue(self.registry.probe("scholar", req)["early_stop_certified"])
        for key in ("top_k", "batch_size"):
            with self.assertRaises(ValueError):
                self.registry.probe("scholar", dict(req, **{key: 0}))

    def test_malformed_native_output_rejected(self):
        for output in (b"", b"NaN 0\n", b"0 0 0\n", b"1 2\n1 2\n"):
            with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0, stdout=output)):
                with self.assertRaises(RuntimeError):
                    kernel_rows(Path("unused"), ["eval"], "", [2])

    @unittest.skipUnless(shutil.which("cc"), "Requires a local C99 compiler")
    def test_binary_cache_does_not_reuse_replaced_executables(self):
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "small.c"
            source.write_text("int main(void) { return 0; }")
            cached = compile_kernel(source)
            self.assertEqual(compile_kernel(source), cached)
            self.assertEqual(cached.parent.stat().st_mode & 0o077, 0)
            cached.write_bytes(b"stale")
            rebuilt = compile_kernel(source)
            self.assertNotEqual(rebuilt, cached)
            self.assertNotEqual(rebuilt.read_bytes(), b"stale")
            source.write_text("int main(void) { return 1; }")
            self.assertNotEqual(rebuilt, compile_kernel(source))


if __name__ == "__main__":
    unittest.main()
