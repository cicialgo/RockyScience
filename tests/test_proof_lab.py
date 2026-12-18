"""Public proof exercise. Pass --require-live for the pinned macOS toolchain."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

_ROOT = str(Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

REQUIRE_LIVE = __name__ == "__main__" and "--require-live" in sys.argv
if __name__ == "__main__" and REQUIRE_LIVE:
    sys.argv.remove("--require-live")

from rockyscience.proof_lab import ProofLab
from rockyscience.packs.math_lean import instrument as lean
from rockyscience.packs.math_lean import lean_core as core


DRAFT = {"lemma": "simp", "claim": "rw [aux a, aux b]"}
COMPLETE = {**DRAFT, "claim": DRAFT["claim"] + "\nexact Nat.add_comm a b"}
INDEXED = {**DRAFT, "claim": DRAFT["claim"] + "\nsimpa only [Nat.zero_add] using Nat.add_right_comm 0 a b"}


class ProofLabTests(unittest.TestCase):
    def setUp(self):
        self.lab = ProofLab()

    def test_public_exercise_and_signature_index_work_offline(self):
        with patch.object(core, "_run") as runner:
            info = self.lab.describe()
            self.assertEqual(info["task_id"], "DEMO-LEAN-01")
            self.assertEqual(info["budget"], 0)
            self.assertEqual(set(info["fields"]), {"lemma", "claim"})
            self.assertEqual(info["statement"].count("#print axioms"), 2)
            self.assertNotIn("MX", json.dumps(info))
            for name in ("Nat.add_right_comm", "Nat.zero_add", "Nat.add_zero"):
                match = self.lab.probe({"search": name})
                self.assertTrue(match["signatures"][0].startswith(name + " "))
                self.assertNotIn("pass", match)
            with self.assertRaises(ValueError):
                self.lab.acquire({})
            runner.assert_not_called()

    def test_only_tactics_for_the_demo_cross_the_input_boundary(self):
        with patch.object(core, "_run") as runner:
            for req in ({"task_id": "MX01", "goals": COMPLETE}, {"template": "theorem x := ..."},
                        {"op": "goals", "goals": COMPLETE}, {"goals": {"claim": "rfl"}},
                        {"goals": dict(COMPLETE, task_id="MX01")}, {"search": ""}):
                with self.assertRaises(ValueError):
                    self.lab.probe(req)
            for answer in ({}, {"lemma": "simp"}, {"lemma": "simp", "claim": 0}, dict(COMPLETE, mode="public")):
                with self.assertRaises(ValueError):
                    self.lab.check(answer)
            for tactic in ("sorry", "admit", "by trivial", "#eval 1", "import Init", "x" * 24001):
                self.assertEqual(self.lab.probe({"lemma": tactic})["status"], "invalid")
                result = self.lab.check(dict(COMPLETE, claim=tactic))
                self.assertEqual(result["status"], "invalid")
                self.assertIs(result["pass"], False)
            runner.assert_not_called()

    def test_unavailable_runtime_and_missing_diagnostics(self):
        for run in ({"side_effect": core.InfraError()}, {"return_value": (0, b"")}):
            with patch.object(core, "_run", **run):
                self.assertEqual(self.lab.probe({"lemma": "simp"})["status"], "unavailable")
                self.assertEqual(self.lab.probe({"goals": COMPLETE})["status"], "unavailable")
                result = self.lab.check(COMPLETE)
                self.assertEqual(result["status"], "unavailable")
                self.assertIs(result["pass"], False)
        with patch.object(core, "pinned", side_effect=core.InfraError()):
            self.assertEqual(self.lab.describe()["status"], "unavailable")
            self.assertIs(self.lab.check(COMPLETE)["pass"], False)

    def test_rejects_unbound_or_incomplete_success_report(self):
        template = self.lab.describe()["statement"].encode()
        full = core.source_for(template, lean._answer(COMPLETE), True)
        digest = core.sha(full.encode())
        both = {"aux": [], "claim": []}
        for compiled, audits in (("0" * 64, both), (digest, {"aux": []}),
                                 (digest, {**both, "claim": ["sorryAx"]}), (digest, None)):
            response = {"compiled": compiled, "status": "verified", "details": {"axioms": audits},
                        "task_id": "DEMO-LEAN-01", "template_sha256": core.sha(template)}
            with patch.object(lean.LeanInstrumentAdapter, "probe", return_value=response):
                result = self.lab.check(COMPLETE)
                self.assertIs(result["pass"], False)
                self.assertEqual(result["status"], "unavailable")

    def test_real_auxiliary_pass_does_not_close_the_main_goal(self):
        first = self.lab.probe({"lemma": "simp"})
        if first["status"] == "unavailable" and not REQUIRE_LIVE:
            self.skipTest(first["feedback"])
        self.assertEqual(first["status"], "lemma_verified")
        self.assertNotIn("pass", first)
        self.assertEqual(set(first["details"]["axioms"]), {"aux"})
        incomplete = self.lab.probe({"goals": DRAFT})
        self.assertEqual(incomplete["status"], "proof_error")
        self.assertEqual(incomplete["details"]["component"], "claim")
        self.assertIs(self.lab.check(DRAFT)["pass"], False)
        for answer in (COMPLETE, INDEXED):
            final = self.lab.check(answer)
            self.assertIs(final["pass"], True, final)
            self.assertEqual(set(final["details"]["axioms"]), {"aux", "claim"})
            self.assertNotEqual(final["compiled"], first["compiled"])
            self.assertNotEqual(final["compiled"], incomplete["compiled"])


if __name__ == "__main__":
    unittest.main()
