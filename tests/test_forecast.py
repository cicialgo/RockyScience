"""Cross-check both Lorenz-96 trajectories independently of the C99 implementation."""
from decimal import Decimal as D, localcontext
import math
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch

_ROOT = str(Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from rockyscience import InstrumentRegistry


def midpoint(x, bias, drag, forcing):
    """50-digit explicit midpoint. Rotate the ring to align its neighbors."""
    with localcontext() as ctx:
        ctx.prec = 50
        dt = D(1) / 40
        drive = [D(forcing) + D(str(b)) for b in bias]
        friction = D(str(drag))

        def rhs(v):
            prev = v[-1:] + v[:-1]
            left = v[-2:] + v[:-2]
            right = v[1:] + v[:1]
            return [f - friction * u + (r-l)*p
                    for f, u, r, l, p in zip(drive, v, right, left, prev, strict=True)]

        state = [1 + 3*D(str(t)) for t in x]
        history = []
        for _ in range(4):
            for _ in range(8):
                mid = [v + dt*k/2 for v, k in zip(state, rhs(state))]
                state = [v + dt*k for v, k in zip(state, rhs(mid))]
            history.extend(state[::3])
        return list(map(float, history)), list(map(float, state))


def asymmetric():
    return dict(op="lorenz96_forecast", x0=[((7*i + 1) % 23)/32 for i in range(24)],
                dF=[((3*i + 2) % 7 - 3)/16 for i in range(24)], kappa=1.125)


class ForecastTests(unittest.TestCase):
    def setUp(self):
        self.registry = InstrumentRegistry(include_user=False)

    @unittest.skipUnless(shutil.which("cc"), "Requires a local C99 compiler")
    def test_all_66_outputs_with_nonuniform_initial_data_and_bias(self):
        req = asymmetric()
        actual = self.registry.probe("phys", req)
        self.assertEqual(set(actual), {"op", "obs_F4p8", "obs_F5p2", "u19_480", "u19_520"})
        for f, obs, end in (("4.8", "obs_F4p8", "u19_480"), ("5.2", "obs_F5p2", "u19_520")):
            readings, terminal = midpoint(req["x0"], req["dF"], req["kappa"], f)
            self.assertEqual(len(actual[obs]), 32)
            for i, (v, target) in enumerate(zip(actual[obs], readings, strict=True)):
                with self.subTest(F=f, station=3*(i % 8), step=8*(1+i//8)):
                    self.assertAlmostEqual(v, target, delta=2e-12)
            self.assertAlmostEqual(actual[end], terminal[19], delta=2e-12)
            self.assertNotAlmostEqual(actual[end], terminal[18], places=6)
            self.assertNotAlmostEqual(actual[end], terminal[20], places=6)
        self.assertNotAlmostEqual(actual["u19_480"], actual["u19_520"], places=6)

    @unittest.skipUnless(shutil.which("cc"), "Requires a local C99 compiler")
    def test_uniform_state_has_signed_scalar_midpoint_solution(self):
        # Spatial advection vanishes for uniform input. With unit drag the
        # midpoint error relative to equilibrium contracts by this exact factor.
        factor = 1 - 0.025 + 0.025**2 / 2
        for anomaly in (0, -8):
            req = dict(op="lorenz96_forecast", x0=[0]*24)
            if anomaly:
                req["dF"] = [anomaly]*24
            actual = self.registry.probe("phys", req)
            for forcing, obs, end in ((4.8, "obs_F4p8", "u19_480"), (5.2, "obs_F5p2", "u19_520")):
                fixed = forcing + anomaly
                for step, value in enumerate(actual[obs]):
                    target = fixed + (1-fixed) * factor**(8*(step//8+1))
                    self.assertAlmostEqual(value, target, delta=1e-13)
                self.assertEqual(actual[end], actual[obs][-1])
                if anomaly:
                    self.assertLess(actual[end], 0)

    @unittest.skipUnless(shutil.which("cc"), "Requires a local C99 compiler")
    def test_old_request_uses_corrected_schema(self):
        req = asymmetric()
        new = self.registry.probe("phys", req)
        old = self.registry.probe("phys", dict(req, op="lorenz96_4dvar"))
        self.assertEqual(old, dict(new, op="lorenz96_4dvar"))
        self.assertFalse({"energy_4p8", "energy_5p2"} & old.keys())
        capabilities = self.registry.adapter("phys").status(Path(".")).capabilities
        self.assertIn("lorenz96_forecast", capabilities)
        self.assertIn("lorenz96_4dvar", capabilities)

    def test_invalid_inputs_rejected_before_kernel_call(self):
        for mod in (dict(x0=[0]*23), dict(dF=[0]*25), dict(x0=[True]*24),
                    dict(dF=[math.nan]*24), dict(kappa=math.inf), dict(kappa=False)):
            with self.subTest(mod=mod), patch("subprocess.run") as launch:
                with self.assertRaises(ValueError):
                    self.registry.probe("phys", dict(asymmetric(), **mod))
                launch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
