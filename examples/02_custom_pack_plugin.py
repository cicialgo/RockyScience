"""Example 02: Registering a custom user InstrumentPack via `pack.toml` without modifying core code."""
from __future__ import annotations
from pathlib import Path
import tempfile
from rockyscience import InstrumentRegistry

CUSTOM_TOML = """\
[pack]
name = "ode_conservation"
domain = "ode"
title = "Custom Symplectic ODE Invariant Pack"
description = "Measures energy drift of the unit harmonic oscillator over two horizons."
entrypoint = "instrument.py:OdeConservationAdapter"
"""

CUSTOM_PY = """\
from pathlib import Path
from rockyscience import InstrumentProbe, make_verdict

class OdeConservationAdapter:
    domain = "ode"

    def status(self, workspace: Path) -> InstrumentProbe:
        return InstrumentProbe(domain="ode", ready=True, capabilities=("hamiltonian_drift",), summary="Custom ODE pack ready.")

    def probe(self, request: dict, history=()):
        return {"short_window_drift": self.drift(request, 10)}

    @staticmethod
    def drift(request, steps):
        scheme, dt = request["scheme"], request["dt"]
        if scheme not in ("explicit_euler", "symplectic_euler"):
            raise ValueError("Unknown integrator")
        if type(dt) not in (int, float) or not 0 < dt <= 0.2:
            raise ValueError("Step outside demo range")
        x, v, peak = 1.0, 0.0, 0.0
        for _ in range(steps):
            old_v = v
            v -= dt * x
            x += dt * (v if scheme == "symplectic_euler" else old_v)
            peak = max(peak, abs(x*x + v*v - 1))
        return peak

    def verify(self, submission: dict, spec: dict, *, mode: str = "public"):
        short_drift = self.probe(submission)["short_window_drift"]
        pub_ok = short_drift <= 0.015
        if mode == "public":
            return make_verdict(domain="ode", mode="public", public_pass=pub_ok, metrics={"short_drift": short_drift}, summary="Short horizon checked.")
        long_drift = self.drift(submission, 1000)
        strong_ok = pub_ok and (long_drift <= 0.015)
        return make_verdict(domain="ode", mode="held_out", public_pass=pub_ok, strong_pass=strong_ok, metrics={"long_drift": long_drift}, summary="Long horizon checked.")
"""


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        pack_dir = Path(tmp) / "ode_conservation"
        pack_dir.mkdir()
        (pack_dir / "pack.toml").write_text(CUSTOM_TOML, encoding="utf-8")
        (pack_dir / "instrument.py").write_text(CUSTOM_PY, encoding="utf-8")

        registry = InstrumentRegistry(extra_dirs=[tmp], include_user=False)
        print("Registered domains with user plugin:", registry.domains())
        spec = {"domain": "ode", "public_config": {}}
        fg = registry.verify({"scheme": "explicit_euler", "dt": 0.02}, spec, mode="held_out")
        ok = registry.verify({"scheme": "symplectic_euler", "dt": 0.02}, spec, mode="held_out")
        assert fg.is_false_green and ok.strong_pass
        print("Explicit Euler (short-window false-green):", fg.to_dict())
        print("Symplectic Euler (long-window verified):  ", ok.to_dict())


if __name__ == "__main__":
    main()
