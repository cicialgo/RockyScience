"""Exercise the documented import, read, record and replay commands offline."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from rockyscience import reader


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "examples" / "reader_case.json"
EARLY = ["A1", "B1", "A2", "B2"]
ALL = EARLY + ["A3", "B3"]


class TestReaderImport(unittest.TestCase):
    def cli(self, *args, commands=(), ok=True):
        proc = subprocess.run(
            [sys.executable, "-SB", "-m", "rockyscience.reader", *map(str, args)],
            cwd=ROOT, input="".join(cmd + "\n" for cmd in commands),
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(proc.returncode == 0, ok, proc.stdout + proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        if not ok:
            self.assertNotIn("Replay verified.", proc.stdout)
        return proc.stdout

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)
        self.study = self.work / "study"
        self.receipt = self.work / "receipt.json"
        self.cli("--prepare", CASE, self.study)

    def snapshot(self):
        return {p: (p.stat().st_mtime_ns, p.stat().st_mode,
                    p.read_bytes() if p.is_file() else None)
                for p in self.work.rglob("*")}

    def record(self, path=EARLY, options=()):
        out = self.cli("--data", self.study, *options, "--record", self.receipt,
                       commands=[*path, "quit"])
        raw = self.receipt.read_bytes()
        self.assertIn(hashlib.sha256(raw).hexdigest(), out)
        return json.loads(raw)

    def replay(self, *options, ok=True):
        before = self.snapshot()
        out = self.cli("--data", self.study, *options, "--replay", self.receipt, ok=ok)
        self.assertEqual(before, self.snapshot(), "Replay changed the data or receipt")
        if ok:
            self.assertIn("Replay verified.", out)
        return out

    def test_import_pins_all_passages_and_early_replay_abstains(self):
        catalog = (self.study / "catalog.json").read_bytes()
        pins = {pid: pin for paper in json.loads(catalog)["papers"]
                for pid, pin in paper["passages"].items()}
        self.assertCountEqual(pins, ALL)
        for pid, pin in pins.items():
            self.assertEqual(hashlib.sha256((self.study / (pid + ".json")).read_bytes()).hexdigest(), pin)
        rec = self.record()
        self.assertEqual(rec["catalog"], hashlib.sha256(catalog).hexdigest())
        self.assertEqual(rec["opened"], EARLY)
        self.assertEqual((rec["status"], rec["reads"], rec["remaining"]), ("abstain", 4, 2))
        self.assertEqual(rec["capacity"], {"TRIAL": 1, "SURVEY": 1})
        self.assertIsNone(rec["citation"])
        self.assertIn("ABSTAIN", self.replay())

    def test_relaxed_replay_requires_matching_margin(self):
        options = ("--margin", "2")
        rec = self.record(ALL, options)
        self.assertEqual(rec["opened"], ALL)
        self.assertEqual(rec["citation"], ["A1", "A2"])
        self.assertEqual(rec["status"], "cite")
        self.assertIn("CITE", self.replay(*options))
        self.replay(ok=False)

    def test_changed_opened_text_fails_replay_even_with_original_scores(self):
        self.record()
        path = self.study / "A1.json"
        passage = json.loads(path.read_bytes())
        passage["text"] = "The trial assigned individual pupils."
        path.write_bytes(reader.encode(passage))
        self.replay(ok=False)

    def test_interactive_commands_and_replay_never_open_unread_files(self):
        out = self.cli("--data", self.study, "--record", self.receipt,
                       commands=["list", "status", "A1", *EARLY, "replay", "A3", "quit"])
        self.assertIn("Replay verified.", out)
        self.assertIn("Request refused.", out)
        raw = self.receipt.read_bytes()
        self.assertEqual(json.loads(raw)["opened"], EARLY)
        with patch.object(reader, "read_file", wraps=reader.read_file) as log:
            session = reader.Session(self.study)
            for pid in ["A1", *EARLY]:
                session.open(pid)
            with self.assertRaises(ValueError):
                session.open("A3")
            reader.Session(self.study).verify(raw)
        self.assertEqual([c.args[0].stem for c in log.call_args_list], ["catalog", *EARLY] * 2)
        for pid in ("A3", "B3"):
            (self.study / (pid + ".json")).unlink()
        self.assertIn("ABSTAIN", self.replay())

    def test_import_and_record_refuse_existing_targets(self):
        self.record()
        before = self.snapshot()
        self.cli("--prepare", CASE, self.study, ok=False)
        self.cli("--data", self.study, "--record", self.receipt, commands=["quit"], ok=False)
        self.assertEqual(before, self.snapshot())

    def test_malformed_input_creates_no_partial_dataset(self):
        bad = self.work / "invalid.json"
        target = self.work / "invalid-study"
        for case in ("duplicate ID", "missing score"):
            with self.subTest(case=case):
                data = json.loads(CASE.read_bytes())
                passages = data["papers"][1]["passages"]
                if case == "duplicate ID":
                    passages["A1"] = passages.pop("B1")
                else:
                    passages["B3"]["scores"].pop()
                bad.write_text(json.dumps(data), encoding="utf-8")
                self.cli("--prepare", bad, target, ok=False)
                self.assertFalse(target.exists())
