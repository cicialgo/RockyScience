"""A rational lower bound on Lorentzian ambiguity under sparse cosine sampling."""
from fractions import Fraction as F
from itertools import combinations
import json

CENTER = F(23, 100)
WIDTH = F(38, 100)
MAX_MOMENT = F(1, 40)
CONTRAST = F(649, 1000)
NEEDED = (1, 2, 3, 4, 5, 7)
BUDGET = 7
AVAILABLE = 12
ORDER = 16
TERMS = 120
LIMIT = F(3, 50)


def check(test):
    if not test:
        raise ArithmeticError("certificate failed")


def lorentzian_moments():
    """Return exact Fourier coefficients of a polynomial and a uniform error."""
    # u = exp(i*t). Stencil stores Laurent coefficients of 10000*(1-D(cos t)).
    scale = 10000
    stencil = [F(-1, 4), CENTER, F(1, 2)-CENTER**2-WIDTH**2, CENTER, F(-1, 4)]
    check(all((v*scale).denominator == 1 for v in stencil + [WIDTH**2]))
    stencil = [int(v*scale) for v in stencil]
    # After j updates poly / scale**j is the sum of j geometric terms times width².
    poly = [0]
    den = 1
    for step in range(1, TERMS + 1):
        new = [0]*(len(poly)+4)
        for i, a in enumerate(poly):
            for offset, b in enumerate(stencil):
                new[i+offset] += a*b
        new[2*step] += int(WIDTH**2*scale)*den
        den *= scale
        poly = new
    check(poly == poly[::-1])
    moments = [F(v, den) for v in poly[2*TERMS:]]
    d_min = WIDTH**2
    d_max = (1+abs(CENTER))**2 + WIDTH**2
    radius = max(abs(1-d_min), abs(1-d_max))
    check(radius < 1)
    return moments, radius**TERMS


def perturbation(missing, sign):
    """Positive-frequency Laurent coefficients. The omitted constant is zero."""
    check(sign in (-1, 1) and missing in NEEDED)
    if missing != 7:
        return {missing: sign*CONTRAST/2}
    return {7*r: CONTRAST*F(ORDER-r, ORDER)*sign**r for r in range(1, ORDER)}


def spectrum(panel, missing, sign):
    """Map positive harmonics to their cosine moments under dtheta/pi."""
    check(len(panel) == BUDGET and missing not in panel)
    check(all(1 <= k <= AVAILABLE and abs(v) <= MAX_MOMENT for k, v in panel.items()))
    extra = perturbation(missing, sign)
    check(set(extra).isdisjoint(panel))
    return panel | extra


def filtered_estimate(v, approx):
    return approx[0]+2*sum(a*approx[k] for k, a in v.items())


def bounds(v, error):
    """Decimal endpoints rounded outwards by exact integer divisions."""
    unit = 10**12
    lo = (v-error)*unit
    hi = (v+error)*unit
    endpoints = (lo.numerator//lo.denominator, -((-hi.numerator)//hi.denominator))
    check(endpoints[0] >= 0)
    return [f"{n//unit}.{n%unit:012d}" for n in endpoints]


def example(panel, missing, approx, error):
    first = spectrum(panel, missing, 1)
    second = spectrum(panel, missing, -1)
    check(all(first[k] == second[k] == panel[k] for k in panel))
    values = sorted(filtered_estimate(v, approx) for v in (first, second))
    check(values[1]-values[0]-2*error > LIMIT)
    return dict(missing_harmonic=missing,
                observed={str(k): str(v) for k, v in panel.items()},
                smaller_output=bounds(values[0], error),
                larger_output=bounds(values[1], error),
                difference=bounds(values[1]-values[0], 2*error))


def main():
    approx, error = lorentzian_moments()
    check(error < F(1, 10**8))
    floor = 1-2*BUDGET*MAX_MOMENT-CONTRAST
    check(floor > 0)
    gaps = {}
    for m in NEEDED:
        one = perturbation(m, 1)
        two = perturbation(m, -1)
        check(all(k == m or k > AVAILABLE for k in one.keys() | two.keys()))
        gap = abs(filtered_estimate(one, approx)-filtered_estimate(two, approx))
        check(gap-2*error > LIMIT)
        gaps[str(m)] = bounds(gap, 2*error)
    panels = list(combinations(range(1, AVAILABLE+1), BUDGET))
    excluded = sum(any(m not in panel for m in NEEDED) for panel in panels)
    check((len(panels), excluded) == (792, 786))
    examples = [
        example({k: (-1)**k*MAX_MOMENT for k in [1, 2, 3, 5, 6, 7, 8]}, 4, approx, error),
        example({k: F(k-5, 250) for k in [1, 2, 3, 4, 5, 6, 8]}, 7, approx, error)
    ]
    report = dict(terms=TERMS, phase_density_floor=str(floor),
                  one_integral_error_upper=bounds(error, F(0))[1],
                  lower_bound_witness_gaps_by_missing_harmonic=gaps,
                  panels=len(panels), panels_ruled_out=excluded,
                  unclassified_panels=len(panels)-excluded, examples=examples)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
