"""Social Science InstrumentPack (`scholar`): EarlyStop reranking, VoI, and econometric gates."""
from __future__ import annotations
import math
import re
from fractions import Fraction
from pathlib import Path
from typing import Any, Sequence

from rockyscience._native import integer, number
from rockyscience.boundary import validate_mode
from rockyscience.protocol import InstrumentProbe, VerificationVerdict, make_verdict


def _identifiers(values) -> list:
    if (not isinstance(values, (list, tuple)) or not values
            or any(type(k) not in (str, int) or not str(k).strip() for k in values)
            or len(set(map(str, values))) != len(values)):
        raise ValueError("Expected distinct nonempty identifiers.")
    return list(values)


def multi_slot_early_stop(papers: Sequence[dict[str, int | str]], required_slots: int = 2) -> dict[str, Any]:
    """Bound the number of slots a single paper can still win."""
    integer(required_slots)
    ids = _identifiers([p["paper_id"] for p in papers])
    upper = {str(k): integer(p["visible_winners"], 0) + integer(p["unread_passages"], 0)
             for k, p in zip(ids, papers)}
    return {"required_slots": required_slots, "max_possible_slots": max(upper.values()),
            "early_abstain_certified": max(upper.values()) < required_slots, "upper_by_paper": upper}


def early_stop_rerank(
    candidates: Sequence[dict[str, Any]], *, top_k: int = 3, batch_size: int = 3,
) -> dict[str, Any]:
    """Replay a closed pool. Display counts simulate inspection under supplied score bounds."""
    integer(top_k, 1, len(candidates))
    integer(batch_size)
    _identifiers([c["id"] for c in candidates])
    pool = []
    for c in candidates:
        upper = number(number(c["proxy_score"]) + number(c["uncertainty_bound"], minimum=0))
        score = number(c["exact_score"])
        # A post-hoc replay cannot certify pruning from a contradicted bound.
        if score > upper:
            raise ValueError("The supplied pool violates an inspection bound.")
        pool.append((upper, score, c["id"]))
    pool.sort(key=lambda item: -item[0])
    inspected = []
    for start in range(0, len(pool), batch_size):
        inspected.extend(pool[start:start + batch_size])
        inspected.sort(key=lambda item: (-item[1], str(item[2])))
        n = len(inspected)
        if top_k <= n < len(pool) and pool[n][0] < inspected[top_k - 1][1]:
            break
    return {"top_k_ids": [item[2] for item in inspected[:top_k]], "displays_used": n,
            "total_candidates": len(pool), "displays_saved": len(pool) - n,
            "early_stop_certified": n < len(pool)}


def honest_donut_rdd(
    samples: Sequence[dict[str, float]], *, donut_radius: float, bandwidth: float,
    max_curvature: float, z_crit: float = 1.959963984540054,
) -> dict[str, float | int]:
    """Local-linear jump with triangular weights, HC1 variance and a curvature bias bound."""
    radius = number(donut_radius, minimum=0)
    width = number(bandwidth, minimum=0)
    curvature = number(max_curvature, minimum=0)
    z = number(z_crit, minimum=0)
    if radius >= width or z == 0:
        raise ValueError("Invalid RDD window or critical value.")
    data = [(number(row["x"]), number(row["y"])) for row in samples]
    kept = [(x, y, 1 - abs(x) / width) for x, y in data if x != 0 and radius <= abs(x) < width]

    def side(sign):
        pts = [(x, y, w) for x, y, w in kept if x * sign > 0]
        n = len(pts)
        if n < 3:
            raise ValueError("At least three positive-weight observations per side are required.")
        sw = math.fsum(w for _, _, w in pts)
        mx = math.fsum(w * x for x, _, w in pts) / sw
        my = math.fsum(w * y for _, y, w in pts) / sw
        xx = math.fsum(w * (x - mx)**2 for x, _, w in pts)
        if xx <= 0 or len({x for x, _, _ in pts}) < 2:
            raise ValueError("Degenerate local design.")
        slope = math.fsum(w * (x - mx) * (y - my) for x, y, w in pts) / xx
        intercept = my - slope * mx
        weights = [(w * (1 / sw - mx * (x - mx) / xx), x, y) for x, y, w in pts]
        variance = n / (n - 2) * math.fsum((l * (y - intercept - slope*x))**2 for l, x, y in weights)
        bias = curvature * math.fsum(abs(l) * x*x for l, x, _ in weights) / 2
        return intercept, variance, bias

    right, vr, br = side(1)
    left, vl, bl = side(-1)
    tau, se, bias = number(right - left), number(math.sqrt(vr + vl)), number(br + bl)
    half = bias + z * se
    return {"tau_hat": tau, "se": se, "worst_case_bias": bias,
            "ci_low": number(tau - half), "ci_high": number(tau + half), "n_effective": len(kept)}


def correlated_source_voi_demo() -> dict[str, Any]:
    """Exact two-network Bayesian VoI check showing identical factual posteriors can reverse optimal next source."""
    # Both networks condition on R_0=1 and share the same joint posterior (00, 01, 10, 11).
    post = (0.10, 0.10, 0.40, 0.40)
    # The two marginal contributions to current Brier risk are 0.16 and 0.25.
    def brier_after_binary_signal(p_prior: float, tpr: float, fpr: float) -> float:
        p_sig1 = p_prior * tpr + (1.0 - p_prior) * fpr
        post1 = (p_prior * tpr) / p_sig1
        post0 = (p_prior * (1.0 - tpr)) / (1.0 - p_sig1)
        return p_sig1 * post1 * (1.0 - post1) + (1.0 - p_sig1) * post0 * (1.0 - post0)

    # Source A observes Y_1: in Net 0 it shares R_0's upstream shock (conditional tpr=0.88, fpr=0.72 given R_0=1),
    # whereas in Net 1 it is conditionally independent given Y_1 (conditional tpr=0.92, fpr=0.08).
    # Source B observes Y_2 independently with accuracy 0.68 in both networks.
    risk_y2_with_B = brier_after_binary_signal(0.50, 0.68, 0.32)
    net0_risk_A = brier_after_binary_signal(0.80, 0.88, 0.72) + 0.25
    net0_risk_B = 0.16 + risk_y2_with_B
    net1_risk_A = brier_after_binary_signal(0.80, 0.92, 0.08) + 0.25
    net1_risk_B = 0.16 + risk_y2_with_B
    return {
        "factual_posterior_net0": post,
        "factual_posterior_net1": post,
        "posteriors_identical": True,
        "net0_optimal_next_source": "source_B" if net0_risk_B < net0_risk_A else "source_A",
        "net1_optimal_next_source": "source_A" if net1_risk_A < net1_risk_B else "source_B",
        "net0_risks": {"source_A": round(net0_risk_A, 6), "source_B": round(net0_risk_B, 6)},
        "net1_risks": {"source_A": round(net1_risk_A, 6), "source_B": round(net1_risk_B, 6)},
    }


def _fields(data, *names):
    if (type(data) is not dict or len(data) != len(names)
            or any(type(k) is not str or k not in names for k in data)):
        raise ValueError("Missing or unexpected fields in inference input.")


def _scalar(value):
    """Use each parsed JSON number's shortest round-trip decimal spelling."""
    x = number(value, minimum=-1e12, maximum=1e12)
    if 0 < abs(x) < 1e-12:
        raise ValueError("Rescale very small nonzero inputs before inference.")
    return Fraction(str(value))


def fay_brr_covariance(request):
    """Fay balanced repeated replication centered on full-sample estimates."""
    _fields(request, "op", "rho", "components")
    rho = _scalar(request["rho"])
    components = request["components"]
    if not 0 <= rho < 1 or type(components) is not list or not 1 <= len(components) <= 16:
        raise ValueError("Use 0 <= rho < 1 and 1 to 16 components.")
    ids = None
    deviations = []
    for component in components:
        _fields(component, "estimate", "replicates")
        point = _scalar(component["estimate"])
        reps = component["replicates"]
        if (type(reps) is not dict or not 2 <= len(reps) <= 256
                or any(type(k) is not str or not re.fullmatch(r"[A-Za-z0-9_.-]{1,48}", k)
                       for k in reps)):
            raise ValueError("Supply 2 to 256 labeled replicate estimates.")
        if ids is None:
            ids = sorted(reps)
        elif reps.keys() != set(ids):
            raise ValueError("All components must have the same replicate IDs.")
        deviations.append([_scalar(reps[key]) - point for key in ids])
    scale = len(ids) * (1 - rho)**2
    cov = [[sum(a * b for a, b in zip(x, y)) / scale for y in deviations]
           for x in deviations]
    return {"replicate_count": len(ids),
            "covariance": [list(map(float, row)) for row in cov],
            "covariance_exact": [list(map(str, row)) for row in cov],
            "standard_errors": [math.sqrt(float(row[i])) for i, row in enumerate(cov)]}


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _maximize(rows, rhs, reward):
    """Maximize reward*x subject to rows*x <= rhs, x >= 0. Exact two-phase simplex."""
    n, m = len(reward), len(rows)
    # Columns are mixture weights, slacks, one artificial variable and the RHS.
    matrix = [row + [Fraction(i == j) for j in range(m)] + [Fraction(-1), rhs[i]]
              for i, row in enumerate(rows)]
    basis = list(range(n, n + m))
    remaining = 512

    def eliminate(row, pivot_row, column):
        factor = row[column]
        if factor:
            row[:] = [x - factor * y for x, y in zip(row, pivot_row)]

    def pivot(i, column):
        nonlocal remaining
        if not remaining:
            raise ValueError("Simplex pivot limit reached. No bounds certified.")
        remaining -= 1
        divisor = matrix[i][column]
        matrix[i] = [v / divisor for v in matrix[i]]
        for j, row in enumerate(matrix):
            if j != i:
                eliminate(row, matrix[i], column)
        basis[i] = column

    def optimize(objective):
        for i, col in enumerate(basis):
            eliminate(objective, matrix[i], col)
        matrix.append(objective)
        # Bland's rule gives a deterministic tie break on degenerate faces.
        while True:
            column = next((j for j in range(n + m) if objective[j] < 0), None)
            if column is None:
                matrix.pop()
                return objective
            eligible = [(matrix[i][-1] / matrix[i][column], basis[i], i)
                        for i in range(m) if matrix[i][column] > 0]
            if not eligible:
                raise ArithmeticError("Unbounded auxiliary problem.")
            pivot(min(eligible)[2], column)

    # One common relaxation makes even negative right hand sides feasible.
    start = min(range(m), key=rhs.__getitem__)
    if rhs[start] < 0:
        pivot(start, n + m)
        phase = optimize([Fraction(0)] * (n + m) + [Fraction(1), Fraction(0)])
        if phase[-1] != 0:
            raise ValueError("No probability mixture satisfies the supplied moments.")
        if n + m in basis:
            i = basis.index(n + m)
            pivot(i, next(j for j in range(n + m) if matrix[i][j]))

    result = optimize([-c for c in reward] + [Fraction(0)] * (m + 2))
    mixture = [Fraction(0)] * n
    for i, col in enumerate(basis):
        if col < n:
            mixture[col] = matrix[i][-1]
    dual = result[n:n + m]
    # Recheck both witnesses against the original constraints, outside the tableau.
    if (min(mixture) < 0 or min(dual) < 0
            or any(_dot(row, mixture) > limit for row, limit in zip(rows, rhs))
            or any(_dot(column, dual) < c for column, c in zip(zip(*rows), reward))
            or not (_dot(reward, mixture) == _dot(rhs, dual) == result[-1])):
        raise ArithmeticError("Endpoint certificate failed.")
    return result[-1], {"mixture": list(map(str, mixture)), "dual": list(map(str, dual))}


def partial_identification(request):
    """Sharp payoff bounds for a finite support with supplied linear moment intervals."""
    _fields(request, "op", "payoff", "moments")
    payoff, moments = request["payoff"], request["moments"]
    if type(payoff) is not list or not 1 <= len(payoff) <= 16:
        raise ValueError("Supply a payoff for each of 1 to 16 types.")
    if type(moments) is not list or len(moments) > 24:
        raise ValueError("Supply at most 24 moment intervals.")
    c = list(map(_scalar, payoff))
    rows = [[Fraction(sign)] * len(c) for sign in (1, -1)]
    rhs = [Fraction(1), Fraction(-1)]
    for moment in moments:
        _fields(moment, "values", "lower", "upper")
        values = moment["values"]
        if type(values) is not list or len(values) != len(c):
            raise ValueError("Expected one moment value per type.")
        lo, hi = _scalar(moment["lower"]), _scalar(moment["upper"])
        if lo > hi:
            raise ValueError("Reversed moment interval.")
        row = list(map(_scalar, values))
        rows.extend([row, [-v for v in row]])
        rhs.extend([hi, -lo])
    neg_low, lower = _maximize(rows, rhs, [-v for v in c])
    high, upper = _maximize(rows, rhs, c)
    return {"lower": float(-neg_low), "upper": float(high),
            "lower_certificate": {"value": str(-neg_low), **lower},
            "upper_certificate": {"value": str(high), **upper}}


class SocialEvidenceAdapter:
    domain = "scholar"

    def status(self, workspace: Path) -> InstrumentProbe:
        return InstrumentProbe(
            domain=self.domain,
            ready=True,
            capabilities=("bm25_stop", "multi_slot_early_stop", "rerank_early_stop", "voi_correlated_sources",
                          "honest_donut_rdd", "fay_brr_covariance", "partial_identification"),
            summary="Closed-pool ranking, source selection, local regression, Fay BRR and mixture bounds.",
        )

    def probe(self, request: dict[str, Any], history: Sequence[dict[str, Any]] = ()) -> dict[str, Any]:
        if type(request) is not dict or type(request.get("op", "")) is not str:
            raise ValueError("Expected a JSON request with a string operation.")
        op = request.get("op", "rerank_early_stop")
        if op == "bm25_stop":
            from rockyscience.bm25_bound import bm25_stop
            result = bm25_stop(request)
        elif op == "fay_brr_covariance":
            result = fay_brr_covariance(request)
        elif op == "partial_identification":
            result = partial_identification(request)
        elif op == "multi_slot_early_stop":
            result = multi_slot_early_stop(request["papers"], request.get("required_slots", 2))
        elif op == "rerank_early_stop":
            result = early_stop_rerank(request["candidates"], top_k=request.get("top_k", 3),
                                       batch_size=request.get("batch_size", 3))
        elif op == "voi_correlated_sources":
            result = correlated_source_voi_demo()
        elif op == "honest_donut_rdd":
            result = honest_donut_rdd(request["samples"], donut_radius=request["donut_radius"],
                                      bandwidth=request["bandwidth"], max_curvature=request["max_curvature"],
                                      z_crit=request.get("z_crit", 1.959963984540054))
        else:
            raise ValueError(f"Unsupported social/scholar probe operation: {op!r}")
        return {"op": op, **result}

    def verify(self, submission: dict[str, Any], spec: dict[str, Any], *, mode: str = "public") -> VerificationVerdict:
        validate_mode(mode)
        cfg = spec.get("public_config", {})
        try:
            allowed = _identifiers(cfg["pool_ids"])
            max_width = number(cfg.get("max_ci_width", 2.5), minimum=0)
        except (KeyError, TypeError, ValueError):
            return make_verdict(domain=self.domain, mode=mode, public_pass=False,
                                summary="A defined evidence pool and interval policy are required.",
                                evidence_tier="unavailable")
        try:
            cited = _identifiers(submission["evidence_ids"])
            lo, hi, tau = (number(submission[k]) for k in ("ci_low", "ci_high", "tau_hat"))
            width = number(hi - lo)
            ok = set(cited) <= set(allowed) and lo <= tau <= hi and 0 < width <= max_width
        except (KeyError, TypeError, ValueError):
            ok = False
        if not ok or mode == "public":
            return make_verdict(domain=self.domain, mode=mode, public_pass=ok,
                                metrics={"cited_count": len(cited), "ci_width": width} if ok else {},
                                summary="Citation and interval checks passed." if ok else "Invalid citation or interval.",
                                evidence_tier="analytic_check")

        # Only host-supplied observations may establish an independent comparison.
        # Do not return the label, fit residual or per-threshold decisions.
        held = spec.get("held_out")
        try:
            truth = number(held["true_tau"])
            tolerance = number(held["max_tau_error"], minimum=0)
            min_width = number(held["min_honest_ci_width"], minimum=0, maximum=max_width)
            fit = honest_donut_rdd(
                held.get("samples", cfg.get("samples")),
                donut_radius=cfg["donut_radius"], bandwidth=cfg["bandwidth"],
                max_curvature=cfg["max_curvature"], z_crit=cfg.get("z_crit", 1.959963984540054),
            )
        except (KeyError, TypeError, ValueError, ArithmeticError):
            return make_verdict(domain=self.domain, mode=mode, public_pass=True, evidence_tier="unavailable",
                                summary="Held-out observations, design or acceptance policy unavailable.")
        strong = (abs(tau - fit["tau_hat"]) <= 1e-6 and lo <= fit["ci_low"] + 1e-6
                  and hi >= fit["ci_high"] - 1e-6 and width >= min_width
                  and lo <= truth <= hi and abs(tau - truth) <= tolerance)
        return make_verdict(domain=self.domain, mode=mode, public_pass=True, strong_pass=strong,
                            summary="RDD replay and acceptance checks passed." if strong else "Held-out RDD checks failed.",
                            evidence_tier="live_toolchain")
