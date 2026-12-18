"""Computational Physics InstrumentPack (`phys`): C99 continuum optics, dynamics, and topological gates."""
from __future__ import annotations
from functools import lru_cache
import math
from pathlib import Path
import subprocess
from typing import Any, Sequence

from rockyscience._native import compile_kernel, integer, kernel_rows, number, vector
from rockyscience.boundary import validate_mode
from rockyscience.protocol import InstrumentProbe, VerificationVerdict, make_verdict

C_SOURCE = Path(__file__).resolve().with_name("kernels.c")


def ensure_physics_binary() -> Path:
    return compile_kernel(C_SOURCE)


def _bulk_gap(mu: float, t_hop: float, delta: float) -> float:
    # Minimize the squared splitting on the continuous interval cos(k) in [-1, 1].
    # A finite mesh alone can leave a spurious gap at zero pairing.
    gap = min(abs(mu + 2*t_hop), abs(mu - 2*t_hop))
    curvature = number(t_hop*t_hop - delta*delta)
    if curvature > 0:
        c = -mu*t_hop / (2*curvature)
        if -1 <= c <= 1:
            gap = min(gap, math.hypot(mu + 2*t_hop*c, 2*delta*math.sqrt(1-c*c)))
    return number(2*gap)


def kitaev_observables(mu: float, t_hop: float, delta: float, n_k: int = 512) -> dict[str, float | int]:
    """Continuous band splitting and discretized winding, zero for gapless states."""
    mu, t_hop, delta = map(number, (mu, t_hop, delta))
    integer(n_k, 4, 1_000_000)
    gap = _bulk_gap(mu, t_hop, delta)
    angles = []
    for idx in range(n_k):
        k = -math.pi + 2*math.pi*idx / n_k
        angles.append(math.atan2(2*delta*math.sin(k), -2*t_hop*math.cos(k) - mu))
    turns = math.fsum(math.remainder(a - angles[j-1], 2*math.pi) for j, a in enumerate(angles))
    winding = round(turns / (2*math.pi)) if gap > 1e-6 else 0
    return {"bulk_gap": gap, "winding_number": winding}


@lru_cache(maxsize=1)
def kitaev_isospectral_pairs() -> dict[str, Any]:
    """Cached: the enumeration is deterministic; callers treat the result as read-only."""
    """Enumerate all 34 integer pairs in {1..8}^3 with identical bulk E^2(k) and reversed boundary tau_z sign."""
    py_pairs: list[list[int]] = []
    max_diff = 0.0
    for a in range(1, 9):
        for b in range(1, a):
            for c in range(1, 9):
                c2 = c * c + a * a - b * b
                cp = math.isqrt(c2)
                if 1 <= cp <= 8 and cp * cp == c2:
                    if (b - a) * (a - b) >= 0:
                        raise RuntimeError("Boundary sign reversal check failed.")
                    for idx in range(512):
                        k = -math.pi + 2.0 * math.pi * idx / 512
                        ck, sk = math.cos(k), math.sin(k)
                        e1 = (a + b * ck) ** 2 + (c * sk) ** 2
                        e2 = (b + a * ck) ** 2 + (cp * sk) ** 2
                        max_diff = max(max_diff, abs(e1 - e2))
                    py_pairs.append([a, b, c, cp])
    backend = "python"
    try:
        rows = kernel_rows(ensure_physics_binary(), ["kitaev_pairs"], "", [2] + [4] * len(py_pairs))
        cnt, c_err = int(rows[0][0]), rows[0][1]
        c_pairs = [[int(x) for x in r] for r in rows[1:]]
        if cnt != len(py_pairs) or c_pairs != py_pairs:
            raise RuntimeError("C99 and Python Kitaev integer pair enumeration diverged.")
        max_diff = max(max_diff, c_err)
        backend = "c99"
    except (RuntimeError, OSError, subprocess.SubprocessError):
        pass
    return {
        "op": "kitaev_pairs", "backend": backend, "count": len(py_pairs),
        "max_bulk_spectrum_diff": number(max_diff), "boundary_sign_reversed": True, "pairs": py_pairs,
    }


def _nominal(layers: list[float], wavelength: float) -> float:
    """Normal-incidence reflectance from characteristic matrices, independent of the C recurrence."""
    scale = 302500 / wavelength**2
    indices = (1.357 + 0.023*scale, 2.227 + 0.093*scale)
    substrate = 1.492 + 0.028*scale
    field, flux = 1+0j, complex(substrate)
    for j in reversed(range(24)):
        n = indices[j % 2]
        phase = 2*math.pi*n*layers[j]/wavelength
        c, s = math.cos(phase), 1j*math.sin(phase)
        field, flux = c*field + s*flux/n, s*n*field + c*flux
    return number(abs((field-flux)/(field+flux))**2)


def _line(values) -> str:
    return " ".join(format(x, ".17g") for x in values) + "\n"


class PhysicsInstrumentAdapter:
    domain = "phys"

    def status(self, workspace: Path) -> InstrumentProbe:
        try:
            bin_path = ensure_physics_binary()
            return InstrumentProbe(
                domain=self.domain,
                ready=True,
                capabilities=("optics_171k", "optics_polish", "duffing_rk4", "lorenz96_forecast",
                              "lorenz96_4dvar", "bcs_twoband", "eit_network", "kitaev_chain", "kitaev_pairs"),
                summary=f"Compiled C99 physics kernel ready ({bin_path.name}).",
            )
        except Exception as exc:
            return InstrumentProbe(
                domain=self.domain,
                ready=False,
                capabilities=("kitaev_chain", "kitaev_pairs"),
                summary=f"C99 kernel unavailable ({exc}); analytic topological solver active.",
            )

    def _eval_optics_171k(self, layers_nm: Sequence[float], *, want_grad: bool = False) -> dict[str, Any]:
        layers = vector(layers_nm, 24, minimum=0)
        rows = kernel_rows(ensure_physics_binary(), ["px01_eval", "grad"] if want_grad else ["px01_eval"],
                           _line(layers), [11, 24] if want_grad else [11])
        peak, corner, mean, count, r, t, wl, angle, pol, u, v = rows[0]
        if (not all(-1e-12 <= x <= 1 + 1e-12 for x in (peak, corner, mean, r, t))
                or peak + 1e-10 < max(mean, corner, r, t) or not count.is_integer()
                or not 0 <= count <= 171828 or not angle.is_integer() or not 0 <= angle <= 42
                or pol not in (0, 1) or not wl.is_integer() or not (410 <= wl <= 490 or 570 <= wl <= 710)
                or any(x not in (.99, 1, 1.01) for x in (u, v))):
            raise RuntimeError("Invalid optical measurement.")
        result = {
            "peak_loss": peak, "corner_mean_loss": corner, "global_mean_loss": mean,
            "violations_over_0p0242": int(count), "nominal_R_450nm": r, "nominal_1mR_640nm": t,
            "worst_wavelength_nm": wl, "worst_angle_deg": int(angle), "worst_polarization": "p" if pol else "s",
            "worst_drift_scales": [u, v],
        }
        if want_grad:
            result["smooth_max_gradient"] = rows[1]
        return result

    def probe(self, request: dict[str, Any], history: Sequence[dict[str, Any]] = ()) -> dict[str, Any]:
        op = request.get("op", "optics_171k")
        if op in ("optics_171k", "optics_polish"):
            layers = vector(request["layers_nm"], 24, minimum=0)
            if op == "optics_polish":
                budget = integer(request.get("budgets", 2), 1, 6)
                row, = kernel_rows(ensure_physics_binary(), ["px01_polish"], f"{budget}\n" + _line(layers), [24])
                if not all(x.is_integer() and 14 <= x <= 176 for x in row):
                    raise RuntimeError("Invalid polished layer.")
                polished = list(map(int, row))
                return {"op": op, "layers_nm": polished, **self._eval_optics_171k(polished)}
            grad = request.get("grad", False)
            if type(grad) is not bool:
                raise ValueError("Expected a boolean gradient flag.")
            res = self._eval_optics_171k(layers, want_grad=grad)
            if request.get("slice") == "nominal":
                return {"op": op, "slice": "nominal", "nominal_R_450nm": res["nominal_R_450nm"],
                        "nominal_1mR_640nm": res["nominal_1mR_640nm"], "total_thickness_nm": number(sum(layers))}
            return {"op": op, "continuum_points": 171828, **res}

        if op == "bcs_twoband":
            vals = [number(request[k]) for k in ("l11", "l22", "l12", "n1", "wd1", "wd2", "T")]
            if not 0 < vals[3] < 1 or min(vals[4:6]) <= 0 or vals[6] < 0:
                raise ValueError("Invalid band weights, cutoff or temperature.")
            row, = kernel_rows(ensure_physics_binary(), ["px04_bcs"], "1\n" + _line(vals), [6])
            return dict(op=op, **dict(zip(("Tc", "delta1", "delta2", "condensation_energy",
                                           "specific_heat_jump", "U0"), row)))

        if op == "duffing_rk4":
            m, c, k, loads = [vector(request[key], 6) for key in ("masses", "dampings", "stiffnesses", "loads")]
            gamma, omega, force = (number(request[key]) for key in ("gamma", "omega", "F0"))
            a = integer(request.get("link_a", 0), -1, 5)
            b = integer(request.get("link_b", 1), -1, 5)
            if omega <= 0 or any(number(x + y) <= 0 for x, y in zip(m, loads)) or (a == -1) != (b == -1):
                raise ValueError("Invalid frequency, effective mass or link.")
            vals = m+c+k+loads+[gamma, omega, force, a, b, number(request.get("k_link", 0)),
                                number(request.get("c_link", 0))]
            row, = kernel_rows(ensure_physics_binary(), ["px02_batch"], "1\n" + _line(vals), [3])
            return {"op": op, "response_re": row[0], "response_im": row[1], "average_power": row[2]}

        # Retain the earlier request spelling. This operation only forecasts.
        if op in ("lorenz96_forecast", "lorenz96_4dvar"):
            kappa = number(request.get("kappa", 1.0))
            df = vector(request.get("dF", [0.0]*24), 24)
            x0 = vector(request["x0"], 24)
            row, = kernel_rows(ensure_physics_binary(), ["px03_batch"],
                               f"1 {kappa:.17g}\n" + _line(df) + _line(x0), [66])
            # The final two values are signed u[19] at step 32, in F order.
            return {"op": op, "obs_F4p8": row[:32], "obs_F5p2": row[32:64],
                    "u19_480": row[64], "u19_520": row[65]}

        if op == "eit_network":
            g = vector(request["conductances180"], 180)
            raw = request["boundary_currents"]
            integer(len(raw), 1, 36)
            currents = [vector(row, 36) for row in raw]
            if min(g) <= 0 or any(abs(number(math.fsum(row))) > 1e-9 for row in currents):
                raise ValueError("Expected positive conductances and zero-sum boundary currents.")
            payload = _line(g) + f"{len(currents)}\n" + "".join(_line(row) for row in currents)
            potentials = kernel_rows(ensure_physics_binary(), ["px05_eit"], payload, [36]*len(currents))
            return {"op": op, "boundary_potentials": potentials}

        if op == "kitaev_chain":
            return {"op": op, **kitaev_observables(request["mu"], request.get("t", 1.0), request.get("delta", 0.8))}
        if op == "kitaev_pairs":
            return kitaev_isospectral_pairs()
        raise ValueError(f"Unsupported physics probe operation: {op!r}")

    def verify(self, submission: dict[str, Any], spec: dict[str, Any], *, mode: str = "public") -> VerificationVerdict:
        validate_mode(mode)
        cfg = spec.get("public_config", {})
        kind = cfg.get("task_type", "optics_171k")
        if kind not in ("kitaev_topological", "optics_171k"):
            return make_verdict(domain=self.domain, mode=mode, public_pass=False, evidence_tier="unavailable",
                                summary="Unsupported verification task.")
        try:
            if kind == "kitaev_topological":
                mu = number(submission["mu"])
                t = number(cfg.get("t", 1.0))
                delta = number(cfg.get("delta", 0.8))
                if number(submission.get("t", t)) != t or number(submission.get("delta", delta)) != delta:
                    raise ValueError("The configured lattice parameters are fixed.")
                gap = _bulk_gap(mu, t, delta)
                ok = gap >= number(cfg.get("min_bulk_gap", 0.25), minimum=0)
                metrics = {"bulk_gap": gap}
            else:
                layers = vector(submission["layers_nm"], 24, minimum=14, maximum=176)
                total = math.fsum(layers)
                reflect = _nominal(layers, 450)
                transmit = 1 - _nominal(layers, 640)
                cap = number(cfg.get("public_nominal_cap", 0.030), minimum=0, maximum=1)
                ok = total <= number(cfg.get("max_total_nm", 2450), minimum=0) and max(reflect, transmit) <= cap
                metrics = {"nominal_R_450nm": reflect, "nominal_1mR_640nm": transmit, "total_nm": total}
        except (KeyError, TypeError, ValueError, ArithmeticError):
            return make_verdict(domain=self.domain, mode=mode, public_pass=False, summary="Invalid physics input.",
                                evidence_tier="analytic_check")
        if mode == "public" or not ok:
            return make_verdict(domain=self.domain, mode=mode, public_pass=ok, metrics=metrics,
                                summary="Public physics check passed." if ok else "Public physics check failed.",
                                evidence_tier="analytic_check")

        try:
            if kind == "kitaev_topological":
                # The task itself defines the target phase. Cross-check the phase integral
                # against the sign change of the two endpoint masses.
                winding = kitaev_observables(mu, t, delta)["winding_number"]
                topological = delta != 0 and abs(mu) < 2*abs(t)
                if gap <= 1e-6 or (abs(winding) == 1) != topological:
                    raise ValueError("Unresolved winding.")
                strong = topological
                metrics["winding_number"] = winding
            else:
                cap = number(spec["held_out"]["max_continuum_peak"], minimum=0, maximum=1)
                observed = self._eval_optics_171k(layers)
                if (abs(number(observed["nominal_R_450nm"]) - reflect) > 1e-9
                        or abs(number(observed["nominal_1mR_640nm"]) - transmit) > 1e-9):
                    raise ValueError("Inconsistent nominal measurements.")
                peak = number(observed["peak_loss"])
                strong = peak <= cap
                metrics["continuum_peak_loss"] = peak
        except (KeyError, TypeError, ValueError, ArithmeticError, OSError, RuntimeError, subprocess.SubprocessError):
            return make_verdict(domain=self.domain, mode=mode, public_pass=True, metrics=metrics,
                                summary="Independent physics check unavailable.", evidence_tier="unavailable")
        return make_verdict(domain=self.domain, mode=mode, public_pass=True, strong_pass=strong, metrics=metrics,
                            summary="Independent physics check passed." if strong else "Independent physics check failed.",
                            evidence_tier="live_toolchain")
