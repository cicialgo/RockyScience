"""Four-resonator demonstration. Exact special values and a numerical matrix check."""
from fractions import Fraction as F
import cmath
import json
import math


def exact_record():
    gamma = F(1, 2)

    def peak(cos_theta):
        return gamma * (gamma**2 + 2) / (gamma**4 + 4*gamma**2 + 2 - 2*cos_theta)

    # At theta = +/- pi/2 and omega = 1 the real and imaginary parts of
    # z^2 are rational. Evaluate both response powers without complex floats.
    a, b = 1 - gamma**2, 2*gamma
    det_squared = (a*a - b*b - 4*a + 2)**2 + (2*a*b - 4*b)**2
    low = ((a-1)**2 + (b-1)**2) / det_squared
    high = ((a-1)**2 + (b+1)**2) / det_squared
    split = peak(1) - peak(-1)
    assert (low, high) == (F(16,2129), F(1040,2129))
    assert (peak(0), peak(-1), peak(1)) == (F(18,49), F(2,9), F(18,17))
    return {
        "gamma": str(gamma),
        "intrinsic_flux_order_in_units_of_pi": ["1/2", "-1/2"],
        "local_minus_im_G00_at_frequency_0": {
            "bias_0": [str(peak(0)), str(peak(0))],
            "bias_pi_over_2": [str(peak(-1)), str(peak(1))],
            "absolute_separation_under_bias": str(split),
            "absolute_error_must_be_strictly_below_for_disjoint_intervals": str(split/2),
        },
        "response_power_at_frequency_1_bias_0": {
            "from_0_to_1": [str(low), str(high)],
            "from_0_to_3": [str(high), str(low)],
            "larger_over_smaller": int(high / low),
        },
    }


def resolvent(omega, gamma, theta):
    # Direct inversion of the driven equations, without the closed forms.
    z = complex(omega, gamma)
    a = [[z*(i == j) for j in range(4)] + [complex(i == j) for j in range(4)]
         for i in range(4)]
    for j in range(4):
        k = (j + 1) % 4
        a[k][j] = -cmath.exp(0.25j * theta)
        a[j][k] = -cmath.exp(-0.25j * theta)
    for j in range(4):
        p = max(range(j,4), key=lambda i: abs(a[i][j]))
        a[p], a[j] = a[j], a[p]
        a[j] = [u / a[j][j] for u in a[j]]
        for i in range(4):
            if i != j:
                a[i] = [u - a[i][j]*v for u,v in zip(a[i], a[j])]
    return [row[4:] for row in a]


def numerical_check(record):
    tol = 1e-11
    def same(a,b):
        assert abs(a-b) < tol, (a,b)

    for j,phi in enumerate((math.pi/2, -math.pi/2)):
        for key,bias in (("bias_0",0), ("bias_pi_over_2",math.pi/2)):
            value = record["local_minus_im_G00_at_frequency_0"][key][j]
            same(-resolvent(0,.5,phi+bias)[0][0].imag, float(F(value)))
        for site in (1,3):
            value = record["response_power_at_frequency_1_bias_0"]["from_0_to_"+str(site)][j]
            same(abs(resolvent(1,.5,phi)[site][0])**2, float(F(value)))

    tests = recoveries = 0
    for gamma in (.2,.5,.83):
        for i in range(-8,9):
            theta = i * math.pi / 8
            c, s = math.cos(theta), math.sin(theta)
            for k in range(-12,13):
                w = k / 4
                z = complex(w,gamma)
                G = resolvent(w,gamma,theta)
                reverse = resolvent(w,gamma,-theta)
                D = z**4 - 4*z*z + 2 - 2*c
                for j in range(4):
                    same(G[j][j], (z**3 - 2*z) / D)
                    for l in range(4):
                        same(G[j][l], reverse[l][j])
                same(abs(G[1][0])**2 - abs(G[3][0])**2, -8*w*gamma*s / abs(D)**2)
                tests += 1
            def inferred_cos(bias):
                readout = -resolvent(0,gamma,theta+bias)[0][0].imag
                return (gamma**4 + 4*gamma**2 + 2 - gamma*(gamma**2+2)/readout)/2
            same(inferred_cos(0), c)
            same(-inferred_cos(math.pi/2), s)
            recoveries += 1
    return {"resolvent_cases":tests, "two_bias_recoveries":recoveries,
            "absolute_tolerance":tol, "passed":True}


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions to run the checks.")
    results = exact_record()
    results["direct_matrix_checks"] = numerical_check(results)
    print(json.dumps(results, indent=2, sort_keys=True))
