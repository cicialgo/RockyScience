"""PB02. Directed integer intervals, transfer derivatives and fixed-scan exhaustion.

This script uses only the published spin-ring law. It does not import a task,
read any observation or need a private instance. Run with python3 -ISB transfer.py.
"""
from hashlib import sha256
from itertools import combinations
import json
from math import comb, factorial

DIGITS = 60
Q = 10**DIGITS
N = 60
SCANS = tuple(range(16))
PAIRS = tuple(combinations(range(8), 2))
STATES = (-1, 1)


def check(condition):
    if not condition:
        raise ArithmeticError("Certificate condition violated")


def exact(x):
    return x, x


def add(x, y):
    return x[0] + y[0], x[1] + y[1]


def neg(x):
    return -x[1], -x[0]


def sub(x, y):
    return add(x, neg(y))


def mul(x, y):
    a, b = x
    c, d = y
    vals = a*c, a*d, b*c, b*d
    return min(vals)//Q, -((-max(vals))//Q)


def scale(x, numerator, denominator=1):
    check(denominator > 0)
    u, v = numerator*x[0], numerator*x[1]
    return min(u, v)//denominator, -((-max(u, v))//denominator)


def ratio(x, y):
    check(y[0] > 0)
    return (min(u*Q//v for u in x for v in y),
            max(-((-u*Q)//v) for u in x for v in y))


def total(items):
    lo = hi = 0
    for a, b in items:
        lo += a
        hi += b
    return lo, hi


def expand(x):
    return x[0]-1, x[1]+1


def series(x):
    # Each exact sin, cos and exp Taylor remainder is below 1/Q for |x|<=1.
    check(-Q <= x[0] <= x[1] <= Q and factorial(N+1) > 3*Q)
    term = exact(Q)
    yield term
    for k in range(1, N+1):
        term = scale(mul(term, x), 1, k)
        yield term


def trig(hundredths):
    """Enclose sine and cosine of an exact angle, measured in radians."""
    check(Q % 25600 == 0)
    terms = list(series(exact(hundredths * (Q//25600))))
    def signed(k):
        return neg(terms[k]) if k % 4 >= 2 else terms[k]
    c = expand(total(signed(k) for k in range(0, N+1, 2)))
    s = expand(total(signed(k) for k in range(1, N+1, 2)))
    for _ in range(8):
        s, c = scale(mul(s, c), 2), sub(mul(c, c), mul(s, s))
    return s, c


def exponential(x):
    half = expand(total(series(scale(x, 1, 2))))
    check(half[0] > 0)
    return mul(half, half)


# An entry stores the zeroth, first and second derivatives with respect to
# one scalar field coupled to the complete magnetic pickup, evaluated at zero.
def times(a, b):
    return (mul(a[0], b[0]),
            add(mul(a[1], b[0]), mul(a[0], b[1])),
            add(add(mul(a[2], b[0]), mul(a[0], b[2])), scale(mul(a[1], b[1]), 2)))


def plus(a, b):
    return tuple(add(u, v) for u, v in zip(a, b))


def matmul(a, b):
    return [[plus(times(row[0], b[0][j]), times(row[1], b[1][j])) for j in range(2)]
            for row in a]


def factors(d, j):
    s = trig(170 * (d+1) * (j+1))[0]
    c = trig(41 * (d+3) * (2*j+1))[1]
    h = add(scale(s, 55, 100), scale(c, 30, 100))
    k = trig(93 * (d+2) * (j+3))[1]
    def entry(a, b, coupling):
        argument = add(scale(h, a), exact(a*b*coupling*(Q//100)))
        e = exponential(argument)
        first = mul(e, scale(k, a))
        return e, first, mul(first, scale(k, a))
    return [[[entry(a, b, coupling) for b in STATES] for a in STATES]
            for coupling in (71, -53)]


def moments(mats, pair):
    state = mats[0][int(0 in pair)]
    for j in range(1, 8):
        state = matmul(state, mats[j][int(j in pair)])
    z, dz, ddz = plus(state[0][0], state[1][1])
    m = ratio(dz, z)
    var = sub(ratio(ddz, z), mul(m, m))
    check(-8*Q <= m[0] <= m[1] <= 8*Q and 0 <= var[0] <= var[1] <= 64*Q)
    return m, var


def table():
    """Yield every pair's mean, variance, centered contrast and certified digit."""
    threshold = 32*(Q//100)
    for d in SCANS:
        mats = [factors(d, j) for j in range(8)]
        observed = [moments(mats, pair) for pair in PAIRS]
        center = scale(total(m for m, _ in observed), 1, len(PAIRS))
        for pair, (mean, var) in zip(PAIRS, observed):
            contrast = sub(mean, center)
            lo, hi = contrast
            if hi <= -threshold:
                digit = 0
            elif lo > threshold:
                digit = 2
            else:
                check(-threshold < lo <= hi <= threshold)
                digit = 1
            yield d, pair, mean, var, contrast, digit


def as_decimal(v):
    return ("-" if v < 0 else "") + str(abs(v)//Q) + "." + str(abs(v) % Q).zfill(DIGITS)


def bracket(x):
    return [as_decimal(u) for u in x]


def distances(patterns):
    """One arbitrary error needs distance at least three on a fixed set."""
    masks = {pair: sum(1 << j for j in SCANS if patterns[pair[0]][j] != patterns[pair[1]][j])
             for pair in combinations(PAIRS, 2)}
    # A superset of an existing difference mask cannot attain a lower distance.
    differences = sorted(set(masks.values()), key=int.bit_count)
    minimal = [x for x in differences if not any(y != x and (y & x) == y for y in differences)]
    results = []
    for size in range(17):
        counts = [0]*(size+1)
        best = -1
        robust = []
        for chosen in combinations(SCANS, size):
            selected = sum(1 << d for d in chosen)
            minimum = min((selected & mask).bit_count() for mask in minimal)
            counts[minimum] += 1
            if minimum >= 3 and not any(row["robust_subsets"] for row in results):
                robust.append(chosen)
            if minimum > best:
                best = minimum
                witness = chosen
                closest = next(pair for pair, mask in masks.items() if (selected & mask).bit_count() == best)
        check(sum(counts) == comb(16, size))
        results.append(dict(size=size, best_distance=best, subsets_by_min_distance=counts,
                            robust_subsets=sum(counts[3:]), first_best_subset=witness,
                            example_closest_pair=closest))
        if robust:
            results[-1]["all_shortest_robust_subsets"] = robust
    return results


def certificate():
    tau = 32*(Q//100)
    rows = list(table())
    patterns = {pair: "".join(str(digit) for d, p, _, _, _, digit in rows if p == pair)
                for pair in PAIRS}
    lines = "".join(f"{a},{b},{word}\n" for (a,b),word in patterns.items())
    check(len(rows) == 448 and len(set(patterns.values())) == 28)
    near = []
    for d, pair, _, _, contrast, digit in rows:
        for t in (-tau, tau):
            gap = sub(contrast, exact(t))
            if gap[1] < 0:
                gap = neg(gap)
            check(gap[0] > 0)
            near.append((gap, d, pair, digit, t, contrast))
    near.sort()
    (lo, hi), d, pair, digit, threshold, contrast = near[0]
    check(hi < near[1][0][0])
    gap = dict(scan=d, bonds=pair, digit=digit, threshold=as_decimal(threshold),
               contrast=bracket(contrast), absolute_gap=bracket((lo, hi)),
               sufficient_uniform_mean_error_strictly_below=as_decimal(lo*14//27))
    inner = max(max(-c[0], c[1]) for _, _, _, _, c, y in rows if y == 1)
    outer = min(max(c[0], -c[1]) for _, _, _, _, c, y in rows if y != 1)
    check(inner < tau < outer)
    # Release only the public distribution, never a particular specimen.
    by_size = distances(patterns)
    return dict(arithmetic_decimal_places=DIGITS, taylor_degree=N,
                contrast_intervals=448,
                max_contrast_width=as_decimal(max(x[1]-x[0] for *_, x, digit in rows)),
                nearest_threshold=gap,
                sufficient_symmetric_threshold_open_interval=bracket((inner, outer)),
                pattern_sha256=sha256(lines.encode("ascii")).hexdigest(),
                codewords=[dict(bonds=p, digits=w) for p, w in patterns.items()],
                fixed_scan_minimum=next(r["size"] for r in by_size if r["robust_subsets"]),
                fixed_scan_distribution=by_size)


if __name__ == "__main__":
    print(json.dumps(certificate(), indent=2, sort_keys=True))
