"""The solver can make mistakes without silently replacing an answer with a request."""
from __future__ import annotations

import contextlib
from hashlib import sha256
import io
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from rockyscience import terminal
from rockyscience.delivery import Delivery


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.d = Delivery("proof", {"lemma", "claim"}, operations={"lean", "check"})
        self.raw = b'{ "lemma":"simp", "claim":"rfl" }\n'

    def test_tool_request_does_not_create_or_edit_a_submission(self):
        request = b'{"lean":' + self.raw + b'}'
        op, body = self.d.write("request.json", request)
        self.assertIsNone(self.d.saved)
        self.assertEqual((op, body["claim"]), ("lean", "rfl"))
        first = self.d.write("result.json", self.raw)
        for _ in range(63):
            self.d.write("request.json", request)
        receipt = self.d.finish().receipt()
        self.assertIs(first, self.d.saved)
        self.assertEqual(receipt, {"task_id": "proof", "revision": 1, "bytes": len(self.raw),
                                   "sha256": sha256(self.raw).hexdigest()})
        for path, body in (("request.json", request), ("result.json", self.raw)):
            with self.assertRaises(ValueError):
                self.d.write(path, body)

    def test_no_submission_inferred_from_a_valid_request(self):
        self.d.write("request.json", b'{"check":' + self.raw + b'}')
        self.assertIsNone(self.d.finish())

    def test_failed_writes_are_recoverable(self):
        first = self.d.write("result.json", self.raw)
        for name, payload in (
            ("result.json", b'{"lean":' + self.raw + b'}'),
            ("result.json", b'{"lemma":"a","claim":"b","check":{}}'),
            ("result.json", b'{"claim":"a"}'),
            ("result.json", b'{"claim":0,"claim":1,"lemma":null}'),
            ("result.json", b'{"claim":NaN,"lemma":null}'),
            ("result.json", b'\xff'), ("result.json", b" " * 131073),
            ("result.json", bytearray(self.raw)),
            ("../result.json", self.raw), ("calc.py", b'{}'),
            ("request.json", self.raw), ("request.json", b'{"lean":{},"check":{}}'),
            ("request.json", b'{"grade":{}}'),
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.d.write(name, payload)
            self.assertIs(first, self.d.saved)
        second = self.d.write("result.json", self.raw.strip())
        self.assertNotEqual(first.digest, second.digest)
        self.assertEqual(second.revision, 2)
        self.assertIs(second, self.d.finish())

    def test_schema_and_scope(self):
        for args in (("", {"x"}), ("id", []), ("id", "claim"), ("id", {"lean"})):
            with self.assertRaises(ValueError):
                Delivery(*args, operations={"lean"})
        other = Delivery("other", {"mu"}, optional={"delta"})
        other.write("result.json", b'{"mu":1,"delta":0.3}')
        with self.assertRaises(ValueError):
            other.write("request.json", b'{"lean":{}}')
        self.assertIsNone(self.d.saved)

    def test_tui_commit_diagnostics_and_context_switch(self):
        inp = io.StringIO('\n'.join([
            "demo phys", 'submit {"mu":1}', 'probe {"op":"kitaev_chain","mu":2.6}',
            'check {"mu":2.6}', 'submit {"probe":{}}', 'receipt', 'open RB-P02', 'receipt',
            'submit {"mu":1}', 'demo lean', 'receipt', 'quit'
        ])+'\n')
        out = io.StringIO()
        with patch('sys.stdin', inp), contextlib.redirect_stdout(out):
            status = terminal.run(SimpleNamespace(tasks=terminal.DEFAULT_TASKS))
        self.assertEqual(status, 1)
        text = out.getvalue()
        self.assertEqual(text.count(sha256(b'{"mu":1}').hexdigest()), 2)
        self.assertEqual(text.count("No change to the saved answer."), 1)
        self.assertIn("No answer saved for this demo", text)
        self.assertIn("Receipt only, no verdict", text)
        self.assertEqual(text.count("| Error:"), 4)
        self.assertNotIn('"strong_pass"', text)


if __name__ == "__main__":
    unittest.main()
