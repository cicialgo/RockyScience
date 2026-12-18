"""Public, dimensionless trimer experiment from the nine-site force design study.

This reproduces the matched-basis, zero-drift case. Observations are conditional
mean forces. We propagate independent measurement noise analytically, as in the
study. Only acquire evaluates the public synthetic potential. Prediction and
checks use the measurements already obtained. This teaching exercise tests fit
consistency and does not measure error against unseen forces.
"""
from __future__ import annotations

import math


_BUDGET = 9
_RIDGE = 0.0005
_SIGMA = 0.025
_TOL = 1e-6
_BASIS = ("r", "r²", "r³", "t²", "t⁴", "rz", "t²z", "rz²", "r²z", "t²z²", "z²/2", "z³/3")
_RANGES = {"full": (1025, 1.0), "inner": (2049, 0.60)}


def _point(index, scale=1.0):
    def fraction(n, base):
        value, weight = 0.0, 1.0
        while n:
            n, digit = divmod(n, base)
            weight /= base
            value += digit * weight
        return value

    return tuple(scale * h * (2 * fraction(index, b) - 1)
                 for h, b in ((.27, 2), (.27, 3), (.63, 5)))


_ORDER = tuple(sorted(range(1, 82), key=lambda n: _point(n)[2]))


def _rows(p):
    """Negative gradient of the twelve energy features in (a, b, z) order."""
    a, b, z = p
    r, t = a + b, a - b
    dr = [1, 2*r, 3*r*r, 0, 0, z, 0, z*z, 2*r*z, 0, 0, 0]
    dt = [0, 0, 0, 2*t, 4*t**3, 0, 2*t*z, 0, 0, 2*t*z*z, 0, 0]
    dz = [0, 0, 0, 0, 0, r, t*t, 2*r*z, r*r, 2*t*t*z, z, z*z]
    return [[-u-v for u, v in zip(dr, dt)], [-u+v for u, v in zip(dr, dt)], [-w for w in dz]]


def _dot(u, v):
    return sum(x*y for x, y in zip(u, v))


def _measure(site):
    # Published coefficients of the synthetic energy in _BASIS order.
    coeff = (.17, 1.55, -.37, 1.24, .52, .21, .46, -.18, .15, .55, 1.2, .24)
    return tuple(_dot(f, coeff) for f in _rows(_point(_ORDER[site])))


def _gram(rows):
    columns = list(zip(*rows))
    return [[_dot(a, b) for b in columns] for a in columns]


def _add(a, b):
    return [[x+y for x, y in zip(u, v)] for u, v in zip(a, b)]


def _cholesky(matrix):
    lower = []
    for i, row in enumerate(matrix):
        out = []
        for j in range(i):
            out.append((row[j] - _dot(out, lower[j])) / lower[j][j])
        out.append(math.sqrt(row[i] - _dot(out, out)))
        lower.append(out)
    return lower


def _inverse(lower):
    # Columns of L^-1, then (L^-1)^T L^-1.
    columns = []
    for j in range(len(lower)):
        col = []
        for i, row in enumerate(lower):
            col.append(((i == j) - _dot(row, col)) / row[i])
        columns.append(col)
    return [[_dot(u, v) for v in columns] for u in columns]


def _design(sites, criterion):
    """Greedily complete a partial design using geometry alone."""
    blocks = [_rows(_point(n)) for n in _ORDER]
    grams = [_gram(b) for b in blocks]
    moment = _gram([row for block in blocks for row in block])
    size = len(_BASIS)
    matrix = [[_RIDGE * (i == j) for j in range(size)] for i in range(size)]
    for site in sites:
        matrix = _add(matrix, grams[site])

    def score(index):
        lower = _cholesky(_add(matrix, grams[index]))
        if criterion == "D":
            return 2 * sum(math.log(row[i]) for i, row in enumerate(lower))
        # The common factor 1/243 in the candidate moment leaves the ranking unchanged.
        return -sum(_dot(row, col) for row, col in zip(moment, _inverse(lower)))

    sequence = []
    while len(sites) + len(sequence) < _BUDGET:
        winner = max((j for j in range(len(blocks)) if j not in sites and j not in sequence), key=score)
        sequence.append(winner)
        matrix = _add(matrix, grams[winner])
    return sequence


def _fit(measurements):
    if not measurements:
        raise ValueError("Acquire a site before fitting or predicting.")
    rows = [row for site in measurements for row in _rows(_point(_ORDER[site]))]
    values = [v for sample in measurements.values() for v in sample]
    gram = _gram(rows)
    for i, row in enumerate(gram):
        row[i] += _RIDGE
    # B = (X^T X + ridge I)^-1 X^T acts on the same measured force vector y.
    transform = [[_dot(v, f) for f in rows] for v in _inverse(_cholesky(gram))]
    coeff = [_dot(v, values) for v in transform]
    residual = math.sqrt(sum((_dot(f, coeff) - y)**2 for f, y in zip(rows, values)) / len(values))
    return coeff, transform, residual


def _prediction(model, region):
    coeff, transform, _ = model
    start, scale = _RANGES[region]
    first = _point(start, scale)
    # For each prediction row f, the variance contribution is sigma² ||f B||².
    covariance = [[_dot(a, b) for b in transform] for a in transform]
    variance_sum = sum(_dot(f, [_dot(row, f) for row in covariance])
                       for n in range(start, start + 160) for f in _rows(_point(n, scale)))
    return {"set": region, "first_halton": start, "first_point": list(first),
            "first_force": [_dot(f, coeff) for f in _rows(first)],
            "rms_noise": _SIGMA * math.sqrt(variance_sum / 480), "components": 480}


def _geometry(site):
    if type(site) is not int or not 0 <= site < len(_ORDER):
        raise ValueError("Use an integer site from 0 to 80.")
    return {"site": site, "halton": _ORDER[site], "point": list(_point(_ORDER[site]))}


class ForceLab:
    """Nine distinct acquisitions per session, each returning three components."""

    fields = frozenset({"full_fz", "inner_fz", "full_rms_noise", "inner_rms_noise"})

    def __init__(self):
        self._samples = {}

    def _status(self):
        return {"budget": _BUDGET, "used": len(self._samples), "remaining": _BUDGET - len(self._samples)}

    def describe(self) -> dict:
        return {
            **self._status(), "sites": list(self._samples),
            "title": "Nine-site force design for a synthetic trimer",
            "task": "Choose nine distinct sites (0..80 in increasing z). Fit ridge forces. "
                    "For full and inner, report first_force[2] as fz and the propagated rms_noise "
                    "over all 160 sites. The check tests agreement with your fitted model.",
            "coordinates": "Dimensionless bond stretches a, b and angle cosine z. Forces follow a, b, z order.",
            "model": "Matched basis, no drift. Observations are mean forces. Independent noise "
                     "is propagated analytically. The RMS noise excludes model bias.",
            "plan": "D maximizes the log determinant of the regularized Gram matrix. I minimizes "
                    "mean ridge leverage across all 243 candidate force rows. Both use only geometry.",
            "ranges": "The full set uses Halton indices 1025..1184. The inner set uses 2049..2208 "
                      "with each coordinate scaled to 60%.",
            "ridge": _RIDGE, "noise_sd": _SIGMA, "absolute_tolerance": _TOL,
            "acquire": {"site": 0},
            "probes": [{"op": "geometry", "site": 0}, {"op": "plan", "criterion": "I"},
                       {"op": "plan", "criterion": "D"}, {"op": "fit"},
                       {"op": "predict", "set": "full"}, {"op": "predict", "set": "inner"}],
            "fields": sorted(self.fields),
        }

    def acquire(self, req: dict) -> dict:
        if type(req) is not dict or req.keys() != {"site"}:
            raise ValueError('Expected {"site":N}.')
        site = req["site"]
        geometry = _geometry(site)
        if site in self._samples:
            raise ValueError("Site already measured. Select another site.")
        if len(self._samples) == _BUDGET:
            raise ValueError("All nine sites have been measured. Use fit or predict.")
        self._samples[site] = _measure(site)
        return {**geometry, "mean_force": list(self._samples[site]), **self._status()}

    def probe(self, req: dict) -> dict:
        if type(req) is not dict:
            raise ValueError("Expected a probe object.")
        op = req.get("op")
        if op == "geometry" and req.keys() == {"op", "site"}:
            result = _geometry(req["site"])
        elif op == "plan" and req.keys() == {"op", "criterion"} and req["criterion"] in ("I", "D"):
            result = {"criterion": req["criterion"], "additional_sites": _design(self._samples, req["criterion"])}
        elif op == "fit" and req.keys() == {"op"}:
            coeff, _, residual = _fit(self._samples)
            result = {"basis": list(_BASIS), "variables": "r=a+b, t=a-b", "coefficients": coeff,
                      "training_rmse": residual}
        elif op == "predict" and req.keys() == {"op", "set"} and req["set"] in ("full", "inner"):
            result = _prediction(_fit(self._samples), req["set"])
        else:
            raise ValueError("Expected geometry with site, plan with criterion I or D, fit, "
                             "or predict with set full or inner.")
        return {**self._status(), **result}

    def check(self, answer: dict) -> dict:
        if type(answer) is not dict or answer.keys() != self.fields:
            raise ValueError("Expected " + ", ".join(sorted(self.fields)) + ".")
        for field, value in answer.items():
            if type(value) not in (int, float) or not -1e6 <= value <= 1e6:
                raise ValueError("Use finite numbers of magnitude at most 1e6.")
            if field.endswith("noise") and value < 0:
                raise ValueError("RMS noise must be nonnegative.")
        if len(self._samples) != _BUDGET:
            return {**self._status(), "pass": False, "reason": "Fit all nine distinct measurements first."}
        model = _fit(self._samples)
        errors = {}
        for region in _RANGES:
            prediction = _prediction(model, region)
            for field, expected in (("fz", prediction["first_force"][2]), ("rms_noise", prediction["rms_noise"])):
                key = f"{region}_{field}"
                errors[key] = abs(answer[key] - expected)
        return {**self._status(), "pass": max(errors.values()) <= _TOL, "absolute_errors": errors,
                "absolute_tolerance": _TOL, "scope": "Public consistency with the fitted trimer only."}

    @staticmethod
    def example() -> list[str]:
        """A complete I-greedy measurement and prediction sequence for a fresh session."""
        return ['lab force', 'probe {"op":"plan","criterion":"I"}',
                *['acquire {"site":%d}' % site for site in _design({}, "I")],
                'probe {"op":"fit"}', 'probe {"op":"predict","set":"full"}',
                'probe {"op":"predict","set":"inner"}']
