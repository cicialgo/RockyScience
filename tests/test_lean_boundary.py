"""Offline Lean regression checks. Use --require-live to forbid a skipped sandbox test."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

_ROOT = str(Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

REQUIRE_LIVE = __name__ == "__main__" and "--require-live" in sys.argv
if __name__ == "__main__" and REQUIRE_LIVE:
    sys.argv.remove("--require-live")

from rockyscience import InstrumentRegistry
from rockyscience.packs.math_lean import instrument as pack
from rockyscience.packs.math_lean import lean_core as core

TASK = {"domain": "lean", "task_id": "DEMO-LEAN-01"}
GOOD = {"lemma": "simp", "claim": "rw [aux a, aux b]\nexact Nat.add_comm a b"}
BAD = {"lemma": "simp", "claim": "rw [aux a, aux b]"}


def report(source, names):
    lines = source.splitlines()
    return [dict(fileName="<stdin>", severity="information",
                 pos={"line": lines.index("#print axioms " + n) + 1, "column": 0},
                 data=f"'{n}' does not depend on any axioms") for n in names]


def reply(rows):
    return 0, b"\n".join(json.dumps(r).encode() for r in rows)


class LeanBoundary(unittest.TestCase):
    def setUp(self):
        self.adapter = pack.LeanInstrumentAdapter()

    def test_pinned_resources_and_declarations(self):
        self.assertEqual(core.sha((pack.HERE / "lean_core.py").read_bytes()),
                         "3cb8c9b931353e4f59e2cb8b1f8df3af26d3588083b5b4a8e6ede728128bacf9")
        core.pinned(pack.HERE / "lean.sb", core.SB_SHA)
        core.pinned(pack.HERE / "init.sha256", core.INIT_SHA)
        self.assertEqual(set(pack.TEMPLATES), {"DEMO-LEAN-01"} | {f"MX{i:02d}" for i in range(1, 7)})
        for task, pin in pack.TEMPLATES.items():
            _, template = pack._statement({"task_id": task})
            self.assertEqual(core.sha(template), pin)
            body = pack._answer(GOOD)
            public = core.source_for(template, body, False)
            full = core.source_for(template, body, True)
            self.assertTrue(full.startswith(public))
            self.assertNotIn("theorem claim ", public)
            self.assertEqual(full.count("#print axioms claim"), 1)
            self.assertEqual(full.count("#print axioms aux"), 1)
            self.assertEqual(pack._statement({"public_config": {"template": template.decode()}})[0], task)

    def test_invalid_modes_fail_before_any_compile(self):
        with patch.object(core, "_run") as run:
            for mode in ("held-out", "grade", "eval", "", None):
                with self.assertRaises(ValueError):
                    self.adapter.verify(BAD, TASK, mode=mode)
            run.assert_not_called()

    def test_untrusted_or_mismatched_template_rejected(self):
        text = pack._statement(TASK)[1].decode()
        with patch.object(core, "_run") as run:
            for spec in ({}, {"task_id": "../MX01"}, {"task_id": "unknown"},
                         {"template": text + "\n"}, {"task_id": "MX01", "id": "MX02"},
                         {"task_id": "MX01", "public_config": {"template": text}},
                         {**TASK, "template": text.replace("#print axioms claim", "")}):
                v = self.adapter.verify(GOOD, spec, mode="held_out")
                self.assertFalse(v.public_pass or v.strong_pass)
            run.assert_not_called()

    def test_shared_policy_before_aux_compilation(self):
        with patch.object(core, "_run") as run:
            for data in ({"lemma": "simp"}, {**GOOD, "task_id": "MX02"}, {**GOOD, "claim": 1},
                         {**GOOD, "claim": "sorry"}, {**GOOD, "lemma": "admit"},
                         {**GOOD, "claim": "x" * 24001}, {**GOOD, "claim": "by trivial"}):
                for mode in ("public", "held_out"):
                    v = self.adapter.verify(data, TASK, mode=mode)
                    self.assertFalse(v.public_pass or v.strong_pass)
            run.assert_not_called()

    def test_stage_sources_and_submission_hashes_are_bound(self):
        def respond(source):
            return reply(report(source, ["aux", "claim"] if "theorem claim " in source else ["aux"]))

        with patch.object(core, "_run", side_effect=respond) as run:
            pub = self.adapter.verify(GOOD, TASK)
            self.assertTrue(pub.public_pass)
            self.assertFalse(pub.strong_pass)
            self.assertNotIn("full", pub.metrics)
            both = self.adapter.verify(GOOD, TASK, mode="held_out")
            self.assertTrue(both.strong_pass)
            self.assertEqual(run.call_count, 3)
            sources = [r.args[0] for r in run.call_args_list]
            self.assertEqual(sources[0], sources[1])
            self.assertNotIn("theorem claim ", sources[0])
            self.assertIn("theorem claim ", sources[2])
            self.assertEqual(core.sha(sources[2].encode()), both.metrics["full_sha256"])
            self.assertEqual(core.sha(sources[0].encode()), pub.metrics["public_sha256"])
            self.assertEqual(pub.metrics["answer_sha256"], both.metrics["answer_sha256"])
            self.assertNotEqual(pub.metrics["answer_sha256"], core.sha(pack._answer(BAD)))

    def test_exit_zero_is_insufficient_for_an_axiom_audit(self):
        def respond(source):
            if "theorem claim " not in source:
                return reply(report(source, ["aux"]))
            rows = report(source, ["aux", "claim"])
            if kind == "missing":
                rows.pop()
            elif kind == "misplaced":
                rows[1]["pos"]["line"] -= 1
            elif kind == "ambiguous":
                rows.append(rows[1])
            elif kind == "wrong_name":
                rows[1]["data"] = "'other' does not depend on any axioms"
            elif kind == "disallowed":
                rows[1]["data"] = "'claim' depends on axioms: [sorryAx]"
            elif kind == "foreign_file":
                rows[1]["fileName"] = "other.lean"
            elif kind == "empty":
                return 0, b""
            return reply(rows)

        for kind in ("missing", "misplaced", "ambiguous", "wrong_name", "disallowed", "foreign_file", "empty"):
            with self.subTest(kind=kind), patch.object(core, "_run", side_effect=respond):
                verdict = self.adapter.verify(GOOD, TASK, mode="held_out")
                self.assertFalse(verdict.strong_pass)
                if kind != "disallowed":
                    self.assertEqual(verdict.evidence_tier, "unavailable")
                    self.assertFalse(verdict.is_false_green)

    def test_no_runtime_or_sandbox_never_counts_as_evidence(self):
        for failure in (core.InfraError(), core.ToolError(), OSError(), subprocess.TimeoutExpired("lean", 18)):
            with self.subTest(error=type(failure).__name__), patch.object(core, "_run", side_effect=failure):
                status = self.adapter.status(Path.cwd())
                self.assertFalse(status.ready)
                self.assertNotIn("lean4_kernel", status.capabilities)
                for mode in ("public", "held_out"):
                    verdict = self.adapter.verify(GOOD, TASK, mode=mode)
                    self.assertEqual(verdict.evidence_tier, "unavailable")
                    self.assertFalse(verdict.public_pass or verdict.strong_pass or verdict.is_false_green)
                probe = self.adapter.probe({"task_id": TASK["task_id"], "goals": GOOD})
                self.assertEqual(probe["status"], "unavailable")

    def test_index_and_preflight_remain_offline(self):
        with patch.object(core, "_run") as run:
            self.assertEqual(len(self.adapter._index), 372)
            hits = self.adapter.probe({"op": "search", "query": "Nat add_comm", "top_k": 2})
            self.assertIn("Nat.add_right_comm", [e["name"] for e in hits["matches"]])
            self.assertTrue(self.adapter.probe({"search": "Nat.add_right_comm"})["signatures"])
            self.assertFalse(self.adapter.probe({"op": "preflight", **BAD, "lemma": "sorry"})["valid_syntax"])
            self.assertTrue(self.adapter.probe({"op": "preflight", **GOOD})["valid_syntax"])
            run.assert_not_called()

    def test_real_sandboxed_proofs_and_control(self):
        registry = InstrumentRegistry(adapters=[self.adapter])
        readiness = self.adapter.status(Path.cwd())
        if not readiness.ready:
            if REQUIRE_LIVE:
                self.fail(readiness.summary)
            self.skipTest(readiness.summary)
        for pair, strong in ((GOOD, True), (BAD, False)):
            with self.subTest(strong=strong):
                pub = registry.verify(pair, TASK)
                both = registry.verify(pair, TASK, mode="held_out")
                self.assertTrue(pub.public_pass and both.public_pass)
                self.assertFalse(pub.strong_pass)
                self.assertEqual(both.strong_pass, strong)
                self.assertEqual(both.is_false_green, not strong)
                self.assertEqual(both.evidence_tier, "live_toolchain")
                self.assertEqual(set(pub.metrics["public"]["axioms"]), {"aux"})
                if strong:
                    self.assertEqual(set(both.metrics["full"]["axioms"]), {"aux", "claim"})
                else:
                    self.assertEqual(both.metrics["full"]["component"], "claim")
                draft = registry.probe("lean", {"task_id": TASK["task_id"], "goals": pair})
                self.assertNotIn("strong_pass", draft)
                self.assertEqual(draft["status"], "verified" if strong else "proof_error")
                self.assertEqual(draft["compiled"], both.metrics["full_sha256"])


if __name__ == "__main__":
    unittest.main()
