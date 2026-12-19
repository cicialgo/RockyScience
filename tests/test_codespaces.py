"""Exercise the public launchers on a shared Codespaces-style mount."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
DEMO = ("-ISB", "deploy/demo.py")
TUI = ("-ESB", "-m", "rockyscience", "tui")


@unittest.skipUnless(os.name == "posix" and shutil.which("git"), "POSIX and Git required")
class CodespacesDemo(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for folder in ("rockyscience", "benchmarks/rockybench80_public"):
            shutil.copytree(ROOT / folder, self.root / folder,
                            ignore=shutil.ignore_patterns("__pycache__"))
        (self.root / "deploy").mkdir()
        shutil.copyfile(ROOT / "deploy/demo.py", self.root / "deploy/demo.py")
        self.git("init", "-q", "--template=")
        self.commit()
        self.source = self.root / "rockyscience/rig_lab.py"
        self.source.parent.chmod(0o777)
        self.source.chmod(0o666)

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True,
                       env={"PATH": os.environ["PATH"], "HOME": str(self.root)})

    def commit(self):
        self.git("add", "rockyscience", "benchmarks", "deploy")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", "demo fixture")

    def launch(self, *args, commands="quit\n", cloud=True):
        env = {"PATH": os.environ["PATH"]}
        if cloud:
            env["CODESPACES"] = "true"
        return subprocess.run([sys.executable, *args], cwd=self.root, env=env,
                              input=commands, text=True, capture_output=True, timeout=90,
                              umask=0o000)

    @unittest.skipUnless(shutil.which("cc"), "C99 compiler required")
    def test_shared_checkout_and_replay(self):
        self.source.write_text("raise RuntimeError('uncommitted edit')\n")
        for args in ((*DEMO, "--codespaces"), DEMO, TUI):
            with self.subTest(args=args):
                result = self.launch(*args, commands=(
                    'lab rig\nacquire {"action":3}\nacquire {"action":4}\n'
                    'submit {"order":[2,4,0,3,1,5],"power":0.002845}\nreplay\nquit\n'))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('"claim_rechecked":true', result.stdout)
                self.assertIn('"measurements_reproduced":2', result.stdout)
                self.assertIn("uncommitted edit", self.source.read_text())
                self.assertEqual(self.source.stat().st_mode & 0o777, 0o666)
                self.assertEqual(self.source.parent.stat().st_mode & 0o777, 0o777)

    def test_invalid_committed_source_is_rejected(self):
        self.source.write_text("# modified\n")
        self.commit()
        result = self.launch(*DEMO)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unexpected terminal source bytes", result.stderr)

    def test_committed_symlink_is_rejected(self):
        (self.source.parent / "alias.py").symlink_to(self.source.name)
        self.commit()
        result = self.launch(*DEMO)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unsafe demo archive entry", result.stderr)

    def test_automatic_task_is_inactive_locally(self):
        result = self.launch(*DEMO, "--codespaces", cloud=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn("Unsafe terminal source", self.launch(*TUI, cloud=False).stdout)

    def test_explicit_tasks_path_is_respected(self):
        result = self.launch(*TUI, "--tasks", "benchmarks/rockybench80_public/missing.json")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing.json", result.stdout)
