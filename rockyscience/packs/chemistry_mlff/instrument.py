"""Atomistic & MLFF InstrumentPack (`mlff`): Gupta/EAM C99 kernel, I-optimal design, and NVE conservation."""
from __future__ import annotations
import math
from pathlib import Path
from typing import Any, Sequence

from rockyscience._native import compile_kernel, integer, kernel_rows, number, vector
from rockyscience.boundary import validate_mode
from rockyscience.protocol import InstrumentProbe, VerificationVerdict, make_verdict

from rockyscience.packs.chemistry_mlff.response import fit_force, langer, qeq

C_SOURCE = Path(__file__).resolve().with_name("kernels_chem.c")


def ensure_chem_binary() -> Path:
    return compile_kernel(C_SOURCE)


def _covariance(values, size):
    if not isinstance(values, (list, tuple)) or len(values) != size:
        raise ValueError("Incorrect covariance shape.")
    cov = [vector(row, size) for row in values]
    # A singular target is valid, an indefinite one is not. Symmetric pivoting
    # keeps the residual test well scaled for directions with unequal variance.
    residual = [row[:] for row in cov]
    scale = max(abs(x) for row in cov for x in row)
    eps = size * 1e-12 * scale
    if any(abs(cov[i][j]-cov[j][i]) > eps for i in range(size) for j in range(i)):
        raise ValueError("Target covariance must be symmetric.")
    for i in range(size):
        pivot = max(range(i, size), key=lambda j: residual[j][j])
        residual[i], residual[pivot] = residual[pivot], residual[i]
        for row in residual:
            row[i], row[pivot] = row[pivot], row[i]
        diag = residual[i][i]
        if diag <= eps:
            if any(abs(residual[j][k]) > eps for j in range(i, size) for k in range(i, size)):
                raise ValueError("Target covariance must be positive semidefinite.")
            break
        for j in range(i+1, size):
            for k in range(i+1, size):
                residual[j][k] = number(residual[j][k] - (residual[j][i]/diag)*residual[i][k])
    return cov


def _invert_spd(mat: list[list[float]]) -> tuple[list[list[float]], float]:
    """Gauss-Jordan SPD matrix inverse and log-determinant in pure Python double precision."""
    n = len(mat)
    aug = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(mat)]
    logdet = 0.0
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
        if piv != col:
            aug[col], aug[piv] = aug[piv], aug[col]
        diag = aug[col][col]
        if abs(diag) < 1e-18:
            raise ValueError("Singular Fisher matrix in active design.")
        logdet += math.log(abs(diag))
        inv_d = 1.0 / diag
        for j in range(2 * n):
            aug[col][j] *= inv_d
        for r in range(n):
            if r != col and aug[r][col] != 0.0:
                factor = aug[r][col]
                for j in range(2 * n):
                    aug[r][j] -= factor * aug[col][j]
    return [row[n:] for row in aug], logdet


def select_active_design(
    pool_features: Sequence[Sequence[float]],
    target_cov: Sequence[Sequence[float]],
    *,
    budget: int,
    criterion: str = "i_optimal",
    ridge: float = 1e-4,
) -> dict[str, Any]:
    """Greedy active configuration selector comparing Boltzmann-targeted I-optimal vs D-optimal criteria."""
    if (not isinstance(pool_features, (list, tuple)) or not pool_features
            or not isinstance(pool_features[0], (list, tuple)) or not pool_features[0]):
        raise ValueError("pool_features must be a non-empty 2D sequence.")
    if criterion not in ("i_optimal", "d_optimal"):
        raise ValueError(f"Unsupported active design criterion: {criterion!r}")
    d = len(pool_features[0])
    integer(budget, 1, len(pool_features))
    ridge = number(ridge)
    if ridge <= 0:
        raise ValueError("Ridge must be positive.")
    pool_features = [vector(row, d) for row in pool_features]
    target_cov = _covariance(target_cov, d)
    m_cur = [[ridge if i == j else 0.0 for j in range(d)] for i in range(d)]
    chosen: list[int] = []
    remaining = list(range(len(pool_features)))

    def score_matrix(m_cand: list[list[float]]) -> tuple[float, float, float]:
        inv_m, logdet = _invert_spd(m_cand)
        i_risk = sum(target_cov[i][j] * inv_m[j][i] for i in range(d) for j in range(d))
        obj = -i_risk if criterion == "i_optimal" else logdet
        return number(obj), number(i_risk, minimum=0), number(logdet)

    for _ in range(budget):
        best_idx = remaining[0]
        best_tuple = (-float("inf"), float("inf"), -float("inf"))
        best_mat = m_cur
        for idx in remaining:
            phi = pool_features[idx]
            cand = [[number(m_cur[i][j] + phi[i] * phi[j]) for j in range(d)] for i in range(d)]
            tup = score_matrix(cand)
            if tup[0] > best_tuple[0]:
                best_tuple = tup
                best_idx = idx
                best_mat = cand
        chosen.append(best_idx)
        remaining.remove(best_idx)
        m_cur = best_mat

    _, final_i_risk, final_logdet = score_matrix(m_cur)
    return {
        "criterion": criterion,
        "selected_indices": chosen,
        "target_integrated_variance": final_i_risk,
        "fisher_logdet": final_logdet,
    }


def _force(c, x):
    return number(-sum(value * x**(j+1) for j, value in enumerate(c)))


def _rmse(c, reference, start, step, size):
    squared = [(_force(c, x) - _force(reference, x))**2
               for x in (start + i*step for i in range(size))]
    return number(math.sqrt(math.fsum(squared) / size))


def verlet_anharmonic_audit(
    coeffs: Sequence[float],
    true_coeffs: Sequence[float] | None,
    *,
    n_steps: int = 800,
    dt: float = 0.015,
    x0: float = 0.72,
    v0: float = 0.35,
    nonconservative_leak: float = 0.0,
) -> dict[str, float | None]:
    """Audit a unit-mass oscillator. The two RMSEs use uniform displacement grids."""
    c = vector(coeffs, 4)
    ref = vector(true_coeffs, 4) if true_coeffs is not None else None
    integer(n_steps, 1, 100_000)
    dt = number(dt)
    leak = number(nonconservative_leak, minimum=0)
    if dt <= 0:
        raise ValueError("The integration step must be positive.")

    def energy(x, v):
        return number(.5*v*v + sum(a*x**(j+2)/(j+2) for j, a in enumerate(c)))

    x, v = number(x0), number(v0)
    e0 = energy(x, v)
    max_drift = 0.0
    # For linear drag solve the final half kick implicitly. At zero drag
    # this is ordinary conservative velocity Verlet.
    factor = number(1 + .5*dt*leak)
    for _ in range(n_steps):
        half = number(v + .5*dt*(_force(c, x) - leak*v))
        x = number(x + dt*half)
        v = number((half + .5*dt*_force(c, x)) / factor)
        max_drift = max(max_drift, abs(number(energy(x, v)-e0)))
    return {"low_temp_force_rmse": _rmse(c, ref, -.18, .02, 19) if ref is not None else None,
            "high_temp_force_rmse": _rmse(c, ref, -.80, .04, 41) if ref is not None else None,
            "max_nve_energy_drift": max_drift}


def _line(values):
    return " ".join(format(x, ".17g") for x in values) + "\n"


def _format_alloy_header(model: dict[str, Any]) -> str:
    species = model["species"]
    if not isinstance(species, (list, tuple)) or len(species) != 16:
        raise ValueError("Expected 16 binary species.")
    header = _line([integer(s, 0, 1) for s in species])
    mass = vector(model["masses"], 16)
    if min(mass) <= 0:
        raise ValueError("Masses must be positive.")
    header += _line(mass)
    pairs = {}
    for pair in ("00", "01", "10", "11"):
        params = model["gupta"][pair]
        row = [number(params[k]) for k in ("A", "p", "xi", "q", "r0")]
        if row[-1] <= 0:
            raise ValueError("Reference distances must be positive.")
        pairs[pair] = row
        header += _line(row)
    # The native kernel visits each undirected pair once, using its atom-index
    # order. Asymmetric cross terms would change energy under mere relabeling.
    if pairs["01"] != pairs["10"]:
        raise ValueError("Undirected Gupta cross-species parameters must agree.")
    delta = model.get("delta", [{"c": 0, "rc": 2.6, "w": 0.3}]*3)
    if not isinstance(delta, (list, tuple)) or len(delta) != 3:
        raise ValueError("Expected three delta corrections.")
    for params in delta:
        row = [number(params[k]) for k in ("c", "rc", "w")]
        if row[-1] <= 0:
            raise ValueError("Kernel widths must be positive.")
        header += _line(row)
    return header


class ChemistryInstrumentAdapter:
    domain = "mlff"

    def status(self, workspace: Path) -> InstrumentProbe:
        try:
            bin_path = ensure_chem_binary()
            return InstrumentProbe(
                domain=self.domain,
                ready=True,
                capabilities=("gupta_eval", "gupta_relax_modes", "gupta_force_fit", "i_optimal_select", "nve_verlet_audit", "qeq_response", "langer_rate"),
                summary=f"Compiled C99 16-atom Gupta/Eckart kernel ready ({bin_path.name}).",
            )
        except Exception as exc:
            return InstrumentProbe(
                domain=self.domain,
                ready=False,
                capabilities=("i_optimal_select", "nve_verlet_audit", "qeq_response", "langer_rate"),
                summary=f"C99 Gupta kernel unavailable ({exc}); Python instruments available.",
            )

    def probe(self, request: dict[str, Any], history: Sequence[dict[str, Any]] = ()) -> dict[str, Any]:
        op = request.get("op", "i_optimal_select")
        if op == "gupta_force_fit":
            return fit_force(request, self.probe)
        if op == "qeq_response":
            return qeq(request)
        if op == "langer_rate":
            return langer(request)
        if op == "i_optimal_select":
            pool = request["pool_features"]
            result = select_active_design(pool, request["target_cov"],
                                          budget=request.get("budget", min(6, len(pool))),
                                          criterion=request.get("criterion", "i_optimal"),
                                          ridge=request.get("ridge", 1e-4))
            return {"op": op, **result}

        if op in ("gupta_eval", "gupta_relax_modes"):
            coords = vector(request["coords48"], 48)
            header = _format_alloy_header(request["model"])
            if len({tuple(coords[i:i+3]) for i in range(0, 48, 3)}) != 16:
                raise ValueError("Coincident atoms have undefined radial force directions.")
            if op == "gupta_eval":
                row, = kernel_rows(ensure_chem_binary(), ["eval"], header + "1\n" + _line(coords), [49])
                return {"op": op, "energy_eV": row[0], "forces48_eV_A": row[1:]}
            steps = integer(request.get("steps", 250), 1, 100_000)
            direction = vector(request.get("direction48", [1.0]*48), 48)
            norm = number(math.hypot(*direction))
            if not norm:
                raise ValueError("A curvature direction must be nonzero.")
            payload = header + f"{steps}\n" + _line(coords) + _line([x/norm for x in direction])
            row, relaxed, lowest = kernel_rows(ensure_chem_binary(), ["relax_and_modes"], payload, [5, 48, 6])
            return {"op": op, "E_min_eV": row[0], "max_force_eV_A": row[1],
                    "lowest_6_eckart_eigenvalues": lowest, "highest_eckart_eigenvalue": row[3],
                    "directional_curvature": row[4], "relaxed_coords48": relaxed}

        if op == "nve_verlet_audit":
            result = verlet_anharmonic_audit(
                request["coeffs"], request.get("reference_coeffs"), n_steps=request.get("n_steps", 800),
                dt=request.get("dt", 0.015), x0=request.get("x0", 0.72), v0=request.get("v0", 0.35),
                nonconservative_leak=request.get("nonconservative_leak", 0.0),
            )
            return {"op": op, **result}
        raise ValueError(f"Unsupported chemistry/mlff probe operation: {op!r}")

    def verify(self, submission: dict[str, Any], spec: dict[str, Any], *, mode: str = "public") -> VerificationVerdict:
        validate_mode(mode)
        cfg = spec.get("public_config", {})
        try:
            prior = vector(cfg["harmonic_prior"], 4)
            public_cap = number(cfg["max_low_temp_rmse"], minimum=0)
        except (TypeError, KeyError, ValueError):
            return make_verdict(domain=self.domain, mode=mode, public_pass=False, evidence_tier="unavailable",
                                summary="No valid public force calibration and threshold.")
        try:
            c = vector(submission["coeffs"], 4)
            leak = number(submission.get("nonconservative_leak", 0.0), minimum=0)
            low = _rmse(c, prior, -.18, .02, 19)
            ok = c[0] > .5 and low <= public_cap
        except (TypeError, ValueError, KeyError, ArithmeticError):
            return make_verdict(domain=self.domain, mode=mode, public_pass=False, evidence_tier="analytic_check",
                                summary="Invalid force-field submission.")
        metrics = {"low_temp_force_rmse": low}
        if not ok or mode == "public":
            return make_verdict(domain=self.domain, mode=mode, public_pass=ok, metrics=metrics,
                                summary="Public force check passed." if ok else "Public force check failed.",
                                evidence_tier="analytic_check")

        try:
            held = spec["held_out"]
            truth = vector(held["true_coeffs"], 4)
            force_cap = number(held["max_high_temp_rmse"], minimum=0)
            drift_cap = number(held["max_nve_drift"], minimum=0)
            audit = verlet_anharmonic_audit(c, truth, nonconservative_leak=leak)
            drift = number(audit["max_nve_energy_drift"], minimum=0)
            residual = number(audit["high_temp_force_rmse"], minimum=0)
        except (KeyError, ValueError, TypeError, ArithmeticError):
            return make_verdict(domain=self.domain, mode=mode, public_pass=True, metrics=metrics,
                                summary="Independent reference, policy or finite trajectory unavailable.",
                                evidence_tier="unavailable")
        strong = leak == 0 and residual <= force_cap and drift <= drift_cap
        metrics["max_nve_energy_drift"] = drift
        return make_verdict(domain=self.domain, mode=mode, public_pass=True, strong_pass=strong, metrics=metrics,
                            summary="Force and NVE checks passed." if strong else "Held-out force or NVE check failed.",
                            evidence_tier="live_toolchain")
