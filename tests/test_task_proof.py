"""Public template binding, diagnostic positions and delivery. No benchmark solutions."""
from __future__ import annotations
from contextlib import redirect_stdout
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch
import hashlib
import json
import unittest
from rockyscience import terminal
from rockyscience.labs import LabSession
from rockyscience.packs.math_lean import instrument as pack
from rockyscience.packs.math_lean import lean_core as core


SAMPLE = {"lemma": "skip\nskip\nskip", "claim": "skip\nskip"}
TEXT = json.dumps(SAMPLE)
COMMAND = json.dumps({"goals": SAMPLE})
KEY = hashlib.sha256(TEXT.encode()).hexdigest()
SUCCESS = ("verified", "compiler test double", {"axioms": {"aux": [], "claim": []}})


def cli(*commands):
    out = StringIO()
    with patch("sys.stdin", StringIO("\n".join((*commands, "quit", "")))), redirect_stdout(out):
        code = terminal.run(SimpleNamespace(tasks=terminal.DEFAULT_TASKS))
    return code, out.getvalue()


def diag(src, line, full=True):
    raw = json.dumps({"fileName": "<stdin>", "severity": "error", "data": "synthetic diagnostic",
                      "pos": {"line": line, "column": 2}}).encode()
    status, feedback, d = core.diagnostics(1, raw, src, full)
    if status != "proof_error":
        raise AssertionError(status)
    return feedback, d


class ProofLocation(unittest.TestCase):
    def test_all_seven_statement_pairs_and_variable_body_lengths(self):
        for task in pack.TEMPLATES:
            _, tpl = pack._statement({"task_id": task})
            skeleton = tpl.decode().splitlines()
            for n in (1, 3, 9):
                data = {"lemma": "\n".join("skip" for _ in range(n)), "claim": SAMPLE["claim"]}
                src = core.source_for(tpl, pack._answer(data), True)
                for name in ("lemma", "claim"):
                    start = 1 + skeleton.index("  <<" + name.upper() + ">>")
                    if name == "claim":
                        start += n - 1
                    for i in range(1, 2 + data[name].count("\n")):
                        text, d = diag(src, start + i - 1)
                        self.assertEqual((name, i, start+i-1), (d["component"], d["proof_line"], d["source_line"]))
                        self.assertIn(f"line {i}:", text)

    def test_header_does_not_claim_a_tactic_line(self):
        _, tpl = pack._statement({"task_id": "MX03"})
        src = core.source_for(tpl, pack._answer(SAMPLE), True)
        for i in (14, 18, 23, 29):
            text, d = diag(src, i)
            self.assertIsNone(d["proof_line"])
            self.assertEqual(d["source_line"], i)
            self.assertIn("declaration", text)

    def test_partial_compiler_and_outside_block(self):
        _, tpl = pack._statement({"task_id": "MX03"})
        src = core.source_for(tpl, pack._answer(SAMPLE), False)
        self.assertEqual(diag(src, 19, False)[1]["proof_line"], 1)
        for i in (1, 22, 400):
            with self.assertRaises(core.ToolError):
                diag(src, i, False)


class TaskProof(unittest.TestCase):
    def test_six_templates_are_available_without_compilation(self):
        with patch.object(core, "_run") as compile_:
            for i in range(1, 7):
                task = f"MX{i:02d}"
                lab = LabSession("proof", proof_task=task)
                spec = lab.status()["instructions"]
                self.assertEqual((spec["task_id"], core.sha(spec["statement"].encode())), (task, pack.TEMPLATES[task]))
                self.assertEqual(lab.guide()[0], "lab proof " + task)
                self.assertEqual(lab.status()["verified_sha256"], [])
            compile_.assert_not_called()

    def test_unknown_targets_and_task_overrides_are_rejected(self):
        with patch.object(core, "_run") as compile_:
            for task in ("mx03", "MX00", "MX07", "MX03.lean", "../MX03", "DEMO-LEAN-01", 3, []):
                with self.assertRaises(ValueError):
                    LabSession("proof", proof_task=task)
            with self.assertRaises(ValueError):
                LabSession("force", proof_task="MX03")
            lab = LabSession("proof", proof_task="MX03")
            with self.assertRaises(ValueError):
                lab.perform("probe", json.dumps({"task_id":"MX04", "goals":SAMPLE}))
            compile_.assert_not_called()

    def test_open_selects_current_statement_for_both_probe_spellings(self):
        with patch.object(core, "_run", side_effect=core.ToolError()) as run:
            code, text = cli("open RB-M03", "probe " + COMMAND, "probe lean " + COMMAND)
            self.assertEqual(code, 0, text[-600:])
            self.assertEqual(run.call_count, 2)
            self.assertTrue(all(a.args[0].startswith("-- M174_Hard") for a in run.call_args_list))

    def test_open_rejects_cross_task_aliases_before_compilation(self):
        with patch.object(core, "_run") as run:
            for bad in ({"task_id": "MX01"}, {"id":"MX04"}, {"public_config":{"id":"MX01"}}, {"template":"bad"}):
                code, text = cli("open RB-M03", "probe " + json.dumps(dict(bad,goals=SAMPLE)))
                self.assertTrue(code == 1 or "invalid" in text)
            run.assert_not_called()

    def test_lemma_cannot_issue_a_complete_receipt(self):
        lab = LabSession("proof", proof_task="MX03")
        with patch.object(pack, "_compile", return_value=("verified", "test", {"axioms":{"aux":[]}})):
            partial = lab.perform("probe", '{"lemma":"skip"}')
            self.assertEqual(partial["scope"], "lemma only")
            self.assertFalse(partial["claim_checked"])
            self.assertFalse(lab.perform("check",TEXT)["pass"])
            self.assertEqual(lab.status()["verified_sha256"], [])
            with self.assertRaises(ValueError):
                lab.perform("submit_verified",KEY)

    def test_full_receipt_is_bound_to_the_public_statement_and_raw_answer(self):
        with patch.object(pack, "_compile", return_value=SUCCESS) as compiler:
            lab = LabSession("proof", proof_task="MX03")
            result = lab.perform("check",TEXT)
            self.assertEqual(result["verified_sha256"], KEY)
            with self.assertRaises(ValueError):
                LabSession("proof", proof_task="MX01").perform("submit_verified", KEY)
            proof = lab.perform("submit_verified", KEY)["receipt"]
            self.assertEqual((proof["task_id"],proof["statement_id"]), ("LAB-PROOF-MX03","MX03"))
            self.assertEqual(proof["template_sha256"],pack.TEMPLATES["MX03"])
            self.assertEqual(proof["sha256"],KEY)
            self.assertEqual(proof["compiled"],result["compiled"])
            self.assertTrue(lab.replay()["claim_rechecked"])
            self.assertEqual(compiler.call_count,3)
            self.assertTrue(all(x==compiler.call_args_list[0] for x in compiler.call_args_list))

    def test_wrong_template_or_statement_with_matching_compiled_digest(self):
        lab = LabSession("proof", proof_task="MX03")
        with patch.object(pack,"_compile",return_value=SUCCESS):
            ok = lab.perform("probe",COMMAND)
        for extra in ({"task_id":"MX01"},{"template_sha256":pack.TEMPLATES["MX01"]}):
            with patch.object(pack.LeanInstrumentAdapter,"probe",return_value=dict(ok,**extra)):
                self.assertFalse(lab.perform("check",TEXT)["pass"])
                self.assertEqual(lab.status()["verified_sha256"], [])

    def test_malformed_bytes_do_not_erase_an_explicitly_selected_proof(self):
        lab=LabSession("proof",proof_task="MX03")
        with patch.object(pack,"_compile",return_value=SUCCESS):
            lab.perform("check",TEXT)
            for bad in (TEXT+TEXT, TEXT+" garbage", COMMAND):
                with self.assertRaises(ValueError):lab.perform("submit",bad)
                self.assertIsNone(lab.delivery.saved)
            self.assertEqual(lab.perform("submit_verified",KEY)["answer"],TEXT)

    def test_starting_another_task_clears_previous_choices(self):
        with patch.object(pack,"_compile",return_value=SUCCESS):
            code, out=cli("lab proof MX03","check "+TEXT,"lab proof MX04","submit_verified "+KEY)
        self.assertEqual(code,1)
        self.assertIn("current proof lab",out)
        self.assertNotIn("claim verified and closed",out)


if __name__ == "__main__":
    unittest.main()
