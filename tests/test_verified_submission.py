"""Exercise the public proof transport with a synthetic compiler, never a grade."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rockyscience import terminal
from rockyscience.labs import LabSession
from rockyscience.packs.math_lean import instrument as lean


FIRST = '{"lemma":"simp","claim":"rfl"}'
SECOND = '{"claim":"simp","lemma":"simp"}'


def key(text):
    return sha256(text.encode("utf-8")).hexdigest()


def cli(*commands):
    out = StringIO()
    stdin = StringIO("\n".join((*commands, "quit", "")))
    with patch("sys.stdin", stdin), redirect_stdout(out):
        code = terminal.run(SimpleNamespace(tasks=terminal.DEFAULT_TASKS))
    return code, out.getvalue()


class ProofDeliveryTests(unittest.TestCase):
    def setUp(self):
        # Model only the compiler boundary. Exercise the actual renderer, source
        # check, session, answer storage, TUI and replay.
        self.audit = {"aux": [], "claim": ["propext"]}
        compiler = patch.object(lean, "_compile", return_value=(
            "verified", "test only", {"axioms": self.audit}
        ))
        self.compile = compiler.start()
        self.addCleanup(compiler.stop)
        self.lab = LabSession("proof")

    def check(self, text):
        verdict = self.lab.perform("check", text)
        self.assertIs(verdict["pass"], True, verdict)
        self.assertEqual(verdict["verified_sha256"], key(text))
        return verdict

    def test_explicit_selection_recompiles_earlier_proof_and_replays(self):
        first = self.check(FIRST)
        newer = self.check(SECOND)
        self.assertNotEqual(first["compiled"], newer["compiled"])
        self.assertIsNone(self.lab.delivery.saved)
        with self.assertRaises(ValueError):
            self.lab.receipt()
        self.assertFalse(self.lab.replay()["claim_rechecked"])
        self.assertEqual(self.lab.status()["verified_sha256"], [key(FIRST), key(SECOND)])
        selected = self.lab.perform("submit_verified", key(FIRST))
        self.assertEqual(selected["answer"], FIRST)
        receipt = selected["receipt"]
        self.assertEqual(receipt["sha256"], key(FIRST))
        self.assertEqual(receipt["compiled"], first["compiled"])
        self.assertIn("axioms_sha256", receipt)
        self.assertTrue(self.lab.replay()["claim_rechecked"])
        self.assertEqual(self.compile.call_count, 4)
        self.assertEqual(self.compile.call_args_list[0], self.compile.call_args_list[2])
        self.assertEqual(self.compile.call_args_list[0], self.compile.call_args_list[3])
        self.assertTrue(all(call.args[1] is True for call in self.compile.call_args_list))
        with self.assertRaisesRegex(ValueError, "closed"):
            self.lab.perform("submit_verified", key(SECOND))

    def test_byte_distinct_envelopes_for_same_source(self):
        alternate = "\t" + FIRST.replace(',"claim"', ', "claim"') + " \r\n"
        a, b = self.check(FIRST), self.check(alternate)
        self.assertEqual(a["compiled"], b["compiled"])
        self.assertNotEqual(a["verified_sha256"], b["verified_sha256"])
        b["verified_sha256"] = "ignored"
        result = self.lab.perform("submit_verified", key(alternate))
        self.assertEqual(result["answer"], alternate)
        self.assertEqual(self.lab.delivery.saved.raw, alternate.encode())

    def test_raw_limit_is_measured_in_utf8_before_canonicalization(self):
        proof = FIRST.replace("rfl", "simp ←")
        exact = proof.replace("{", "{" + " " * (64000 - len(proof.encode())))
        over = exact + " "
        self.assertLessEqual(len(over), 64000)
        for cmd in ("check", "submit"):
            with self.subTest(cmd=cmd):
                if cmd == "check":
                    self.assertEqual(self.lab.perform(cmd, over)["status"], "invalid")
                else:
                    with self.assertRaises(ValueError):
                        self.lab.perform(cmd, over)
                self.compile.assert_not_called()
                self.assertEqual(self.lab.status()["verified_sha256"], [])
        self.check(exact)
        self.assertEqual(self.lab.perform("submit_verified", key(exact))["receipt"]["bytes"], 64000)

    def test_invalid_retype_or_failed_check_preserves_selected_bytes(self):
        self.check(FIRST)
        for bad in (FIRST + "}", FIRST + SECOND, FIRST[:-1] + ',"claim":"rfl"}',
                    '{"lemma":"simp"}', FIRST.replace("rfl","sorry"), FIRST + "\u00a0"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.lab.perform("submit", bad)
        original = self.compile.return_value
        self.compile.return_value = ("proof_error", "open goals", {"component": "claim"})
        self.assertFalse(self.lab.perform("check", SECOND)["pass"])
        self.assertEqual(self.lab.status()["verified_sha256"], [key(FIRST)])
        with self.assertRaises(ValueError):
            self.lab.perform("submit_verified", key(SECOND))
        self.compile.return_value = original
        self.assertEqual(self.lab.perform("submit_verified", key(FIRST))["answer"], FIRST)

    def test_probes_and_forged_hashes_cannot_submit(self):
        goals = self.lab.perform("probe", '{"goals":' + FIRST + '}')
        self.assertEqual(goals["status"], "verified")
        self.assertEqual(self.lab.status()["verified_sha256"], [])
        with self.assertRaises(ValueError):
            self.lab.perform("submit_verified", key(FIRST))
        draft = self.check(FIRST)
        before = self.compile.call_count
        for invalid in (draft["compiled"], "0"*64, key(FIRST)[:16], "", json.dumps(draft)):
            with self.assertRaises(ValueError):
                self.lab.perform("submit_verified", invalid)
        for session in (LabSession("proof"), LabSession("force")):
            with self.assertRaises(ValueError):
                session.perform("submit_verified", key(FIRST))
        self.assertEqual(self.compile.call_count, before)
        self.assertIsNone(self.lab.delivery.saved)

    def test_fail_closed_on_missing_compiler_bad_or_changed_audits(self):
        self.check(FIRST)
        before = self.compile.return_value
        for audits in ({"aux": []}, {"aux": [], "claim": ["sorryAx"]},
                       {"aux": [], "claim": ["Quot.sound"]}):
            self.compile.return_value = ("verified", "test only", {"axioms": audits})
            with self.subTest(audits=audits), self.assertRaises(ValueError):
                self.lab.perform("submit_verified", key(FIRST))
            self.assertIsNone(self.lab.delivery.saved)
        self.compile.side_effect = OSError("not available")
        with self.assertRaisesRegex(ValueError, "unavailable"):
            self.lab.perform("submit_verified", key(FIRST))
        self.assertEqual(self.lab.status()["state"], "open")
        self.compile.side_effect = None
        self.compile.return_value = before
        self.assertEqual(self.lab.perform("submit_verified", key(FIRST))["answer"], FIRST)

    def test_reject_wrong_source_or_storage_before_committing(self):
        selected = self.check(FIRST)
        with patch.object(lean.LeanInstrumentAdapter, "probe", return_value={**selected, "compiled": "0"*64}):
            with self.assertRaises(ValueError):
                self.lab.perform("submit_verified", key(FIRST))
        raw, digest = self.lab._verified[key(FIRST)]
        self.lab._verified[key(FIRST)] = raw + b" ", digest
        with self.assertRaisesRegex(ValueError, "bytes differ"):
            self.lab.perform("submit_verified", key(FIRST))
        self.assertIsNone(self.lab.delivery.saved)

    def test_direct_submit_and_replay_remain_independent(self):
        self.check(FIRST)
        submission = self.lab.perform("submit", SECOND)
        self.assertEqual(submission["answer"], SECOND)
        self.assertTrue(self.lab.replay()["claim_rechecked"])
        self.compile.return_value = ("verified", "test only", {"axioms": {"aux": [], "claim": []}})
        with self.assertRaisesRegex(ValueError, "differs"):
            self.lab.replay()

    def test_terminal_keeps_payload_whitespace_and_runs_real_session_commands(self):
        text = " \t" + FIRST + "\t "
        code, out = cli("lab proof", "check " + text, "check " + SECOND, "status",
                        "submit_verified " + key(text), "receipt", "replay")
        self.assertEqual(code, 0, out)
        self.assertIn("submit_verified " + key(text), out)
        self.assertIn('"sha256":"' + key(text) + '"', out)
        self.assertIn('"claim_rechecked":true', out)
        self.assertNotIn("strong_pass", out)

    def test_failed_switch_keeps_drafts_receipts_and_demo_submissions(self):
        code, out = cli("lab proof", "check " + FIRST, "open unknown", "demo missing",
                        "submit_verified " + key(FIRST), "open unknown", "demo missing",
                        "receipt", "replay", "demo phys", 'submit {"mu":1}', "open unknown",
                        "demo missing", "receipt")
        self.assertEqual(code, 1)
        self.assertEqual(out.count("| Error:"), 6, out)
        self.assertIn('"claim_rechecked":true', out)
        self.assertEqual(out.count(key('{"mu":1}')), 2)
        self.assertEqual(out.count('"sha256":"' + key(FIRST) + '"'), 2)

    def test_switching_context_discards_verified_proofs(self):
        code, out = cli("lab proof", "check " + FIRST, "open RB-M01", "submit_verified " + key(FIRST),
                        "lab proof", "submit_verified " + key(FIRST), "status")
        self.assertEqual(code, 1)
        self.assertEqual(out.count("| Error:"), 2)
        self.assertNotIn("claim verified and closed", out)


if __name__ == "__main__":
    unittest.main()
