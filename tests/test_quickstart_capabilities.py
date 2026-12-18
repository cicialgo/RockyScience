"""Keep the Python quickstart useful when optional native kernels are absent."""
from contextlib import ExitStack, redirect_stdout
from io import StringIO
import unittest
from unittest.mock import patch

from rockyscience import cli, InstrumentProbe, InstrumentRegistry
from rockyscience.packs.math_lean import lean_core


class QuickstartCapabilities(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        # Both packs use this lookup before consulting any binary cache.
        stack.enter_context(patch("rockyscience._native.shutil.which", return_value=None))
        stack.enter_context(patch.object(lean_core, "_run", side_effect=OSError("No Lean")))
        self.registry = InstrumentRegistry(include_user=False)
        self.phys = self.registry.adapter("phys")
        stack.enter_context(patch.object(cli, "InstrumentRegistry", return_value=self.registry))

    def test_no_compiler_runs_real_analytic_checks(self):
        output = StringIO()
        with patch.object(self.phys, "probe", wraps=self.phys.probe) as probe, redirect_stdout(output):
            self.assertEqual(cli.main(["quickstart"]), 0)
        self.assertEqual([c.args[0]["op"] for c in probe.call_args_list], ["kitaev_chain"])
        text = output.getvalue()
        self.assertIn("[SKIP] optics_171k", text)
        self.assertIn("Kitaev chain bulk gap=1.8000", text)
        self.assertNotIn("24-layer nominal", text)
        for domain in ("PHYS", "MLFF", "SCHOLAR"):
            self.assertIn("[PASS] DEMO-" + domain + "-01", text)
        self.assertIn("Quickstart checked 3/4 domains, skipped 1.", text)

    def test_advertised_optics_failure_is_not_hidden(self):
        status = InstrumentProbe("phys", True, ("optics_171k", "kitaev_chain"), "C99 ready")
        with (patch.object(self.phys, "status", return_value=status),
              patch.object(self.phys, "_eval_optics_171k", side_effect=RuntimeError("invalid optics")),
              redirect_stdout(StringIO()), self.assertRaisesRegex(RuntimeError, "invalid optics")):
            cli.main(["quickstart"])
