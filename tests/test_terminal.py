"""Public-terminal integrations. No network, compiler or model is required."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from rockyscience import discover_packs, terminal
from rockyscience.cli import main
from rockyscience.packs.math_lean import lean_core


def session(*commands, path=None, interactive=False):
    source = io.StringIO("\n".join(commands) + "\n")
    source.isatty = lambda: interactive
    out = io.StringIO()
    argv = ["tui"] if path is None else ["tui", "--tasks", str(path)]
    with patch("sys.stdin", source), contextlib.redirect_stdout(out):
        code = main(argv)
    return code, out.getvalue()


class PublicTerminal(unittest.TestCase):
    def test_list_and_progressive_disclosure(self):
        catalog = terminal._catalog(terminal.DEFAULT_TASKS)
        self.assertEqual(80, len(catalog))
        self.assertEqual(113, sum(len(row["attachments"]) for row, views in catalog.values()))
        code, menu = session("list")
        self.assertEqual(0, code)
        for task, (row, _) in catalog.items():
            self.assertIn(task, menu)
            self.assertNotIn(row["prompt"][:36], menu)
        row, views = catalog["RB-P02"]
        attachment = terminal._json(row["attachments"]["rig_spec.json"])
        opening = session("open RB-P02")[1]
        self.assertIn(row["prompt"][:48], opening)
        self.assertIn("rig_spec.json", opening)
        self.assertNotIn(attachment, opening)
        self.assertNotIn("Optional domain instruments.", opening)
        self.assertNotIn("Use only task.json and result.json.", opening)
        self.assertIn(attachment, session("open RB-P02", "data rig_spec.json")[1])
        standard = session("open RB-P02", "view V")[1]
        self.assertIn("Use only task.json and result.json.", standard)
        self.assertNotIn("Optional domain instruments.", standard)
        extra = views["S"][len(views["V"])+2:][:65]
        self.assertIn(extra, session("open RB-P02", "view S")[1])
        diff = session("open RB-P02", "view diff")[1]
        self.assertIn(extra, diff)
        self.assertNotIn(attachment, diff)
        self.assertNotIn("Use only task.json and result.json.", diff)
        self.assertIn("separate evaluation environment", diff)

    def test_external_mirror_integrity_and_symlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "public_copy"
            shutil.copytree(terminal.DEFAULT_TASKS.parent, root)
            task_path = root / "tasks.json"
            self.assertEqual(0, session("list", path=task_path)[0])
            for name in ("public.sha256", "tasks.json", "public/SRB-S06.json"):
                test = root / name
                original = test.read_bytes()
                test.write_bytes(original + b" ")
                code, output = session("open RB-M01", path=task_path)
                self.assertEqual(2, code)
                self.assertIn("SHA-256 mismatch", output)
                self.assertNotIn("harmonic oscillator", output)
                test.write_bytes(original)
            mirror = root / "public"
            mirror.rename(root / "renamed")
            mirror.symlink_to(root / "renamed", target_is_directory=True)
            self.assertEqual(2, session("list", path=task_path)[0])

    def test_problem_hash_binds_original_attachment_order_and_contents(self):
        records = json.loads(terminal.DEFAULT_TASKS.read_bytes())["tasks"]
        row = next(r for r in records if len(r["attachments"]) == 2)
        self.assertTrue(terminal._problem(row).startswith(row["prompt"]))
        files = row["attachments"]
        with self.assertRaisesRegex(ValueError, "Problem digest"):
            terminal._problem(dict(row, attachments=dict(reversed(list(files.items())))))
        with self.assertRaisesRegex(ValueError, "Problem digest"):
            terminal._problem(dict(row, attachments={**files, "another.json": 0}))
        with self.assertRaisesRegex(ValueError, "Prompt digest"):
            terminal._problem(dict(row, prompt=row["prompt"].strip()))
        with self.assertRaisesRegex(ValueError, "Invalid attachment"):
            terminal._problem(dict(row, attachments={"../secret.json": {}}))

    def test_no_shell_file_arguments_or_research_grading(self):
        with patch("rockyscience.protocol.discover_packs", wraps=discover_packs) as discover, \
                patch.object(terminal.InstrumentRegistry, "verify") as verify, \
                patch("subprocess.run") as external:
            code, out = session("open RB-P02", "data ../tasks.json", "data /etc/passwd",
                                "grade {}", "acquire {}", "check {}", "race [{},{}]",
                                "!echo HELLO", "probe /etc/passwd", "demo phys",
                                "check @input.json", 'check {"mu":1,"mode":"held_out"}',
                                "probe " + json.dumps({"op": "test\x1b[2J"}), "help")
            discover.assert_called_once_with(include_user=False)
            verify.assert_not_called()
            external.assert_not_called()
        self.assertEqual(1, code)
        self.assertNotIn("\x1b", out)
        self.assertIn("Unknown attachment", out)
        self.assertIn("One command per line", out)

    def test_all_demos_and_public_modes(self):
        with patch.object(lean_core, "_run", side_effect=OSError("no Lean")):
            code, out = session("demo lean", 'probe {"search":"Nat.add"}',
                                'check {"lemma":"rfl","claim":"rfl"}',
                                "demo phys", 'probe {"op":"kitaev_chain","mu":1}', 'check {"mu":2}',
                                "demo mlff", 'probe {"op":"nve_verlet_audit","coeffs":[3,0,1,0]}',
                                'check {"coeffs":[3,0,1,0]}', "demo scholar",
                                'probe {"op":"voi_correlated_sources"}',
                                'check {"evidence_ids":["NBER-28411"],"ci_low":0,"ci_high":1,"tau_hat":0.5}')
        self.assertEqual(0, code, out)
        for field in ("signatures", "public UNAVAILABLE", "winding_number", "public FAIL",
                      "max_nve_energy_drift", "low_temp_force_rmse", "posteriors_identical",
                      "cited_count", "public PASS"):
            self.assertIn(field, out)
        self.assertNotIn("strong_pass", out)
        self.assertNotIn("held_out", out)

    def test_anonymous_comparison_and_one_vote(self):
        with patch.object(terminal.secrets, "randbelow", return_value=1):
            code, out = session("demo phys", 'race [{"mu":1},{"mu":2}]', "vote B", "vote A")
        self.assertEqual(1, code)
        before, after = out.split("Human vote B")
        self.assertNotIn("input 1", before)
        self.assertIn('A  {"mu":2}', before)
        self.assertIn('B  {"mu":1}', before)
        self.assertEqual(2, before.count('"bulk_gap"'))
        self.assertIn("A = input 2, B = input 1", after)
        self.assertIn("No pending race", after)

    def test_changed_context_cancels_ballot(self):
        for command in ("demo scholar", "open RB-S01", "open missing", "race []"):
            with self.subTest(command=command):
                code, out = session("demo phys", 'race [{"mu":1},{"mu":2}]', command, "vote A")
                self.assertEqual(1, code)
                self.assertIn("No pending race", out)

    def test_reject_ambiguous_json_and_continue(self):
        bad = ['check {"mu":1,"mu":2}', 'check {"mu":NaN}', 'check {"mu":1e999}',
               'probe {"op":"kitaev_chain","mu":-Infinity}', 'probe {"q":{"i":1,"i":2}}',
               'race [{"mu":1,"mu":2},{}]', 'race [{"mu":1},{"mu":Infinity}]',
               'race [{"mu":1},{"mu":2}],"side":1', "x" * (terminal.LIMIT + 1)]
        code, out = session("demo phys", *bad, 'check {"mu":1}', "quit")
        self.assertEqual(1, code)
        self.assertEqual(len(bad), out.count("| Error:"), out)
        self.assertEqual(1, out.count("public PASS"))

    def test_interactive_usage_without_corpus(self):
        with patch.object(terminal, "DEFAULT_TASKS", Path("missing/tasks.json")):
            code, out = session("list", "demo phys", 'check {"mu":1}', "quit", interactive=True)
        self.assertEqual(0, code)
        self.assertIn("Supply --tasks", out)
        self.assertIn("rockyscience[phys]>", out)
        self.assertIn("public PASS", out)

    def test_pipe_can_wait_for_comparison_before_voting(self):
        snapshots = []

        class Pipe(io.StringIO):
            def flush(self):
                snapshots.append(self.getvalue())
                super().flush()

        commands = io.StringIO('demo phys\nrace [{"mu":1},{"mu":2}]\nvote tie\nquit\n')
        out = Pipe()
        with patch("sys.stdin", commands), contextlib.redirect_stdout(out):
            self.assertEqual(main(["tui"]), 0)
        self.assertTrue(any("Blind comparison" in s and "Human vote" not in s for s in snapshots))
        self.assertIn("Human vote TIE", out.getvalue())


if __name__ == "__main__":
    unittest.main()
