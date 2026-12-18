"""Independent exact check of seven-sample aperture certificates. Stdlib only."""
from fractions import Fraction as Q
from itertools import combinations, product
from math import comb, gcd, lcm
from pathlib import Path
import json
import sys

R = Q(1, 40)
TARGET = Q(3, 50)
REQUIRED = frozenset([1, 2, 3, 4, 5, 7])
OTHERS = sorted(set(range(1, 13))-REQUIRED)
SCALE = 10**10


def ensure(ok):
    if not ok:
        raise ArithmeticError("Invalid aperture certificate")


def floor10(x):
    return (SCALE*x).__floor__()


def ceil10(x):
    return (SCALE*x).__ceil__()


def cos_poly(k, x):
    # Real part of (x + i sin(theta))**k, continued as a polynomial to all x.
    return sum(comb(k, 2*j)*x**(k-2*j)*(x*x-1)**j for j in range(k//2+1))


def primitive(a):
    while a and not a[-1]:
        a.pop()
    if not a:
        return []
    den = lcm(*(x.denominator for x in a))
    p = [int(x*den) for x in a]
    factor = gcd(*p)
    return [v//factor for v in p]


def interpolate(values):
    # Forward differences in the Newton basis at 0, 1, ..., d.
    p = [Q(0)]*len(values)
    basis = [Q(1)]
    step = 0
    while values:
        for j, v in enumerate(basis):
            p[j] += v*values[0]
        values = [b-a for a,b in zip(values, values[1:])]
        basis = [(b-step*a)/(step+1) for a,b in zip(basis+[Q(0)], [Q(0)]+basis)]
        step += 1
    return primitive(p)


def sturm_positive(p):
    ensure(len(p) > 1)
    chain = [p, primitive([i*v for i,v in enumerate(p)][1:])]
    while len(chain[-1]) > 1:
        a, b = chain[-2:]
        r = a[:]
        while r and len(r) >= len(b):
            t = Q(r[-1], b[-1])
            k = len(r)-len(b)
            for j, c in enumerate(b):
                r[k+j] -= t*c
            while r and not r[-1]:
                r.pop()
        # The strict residuals provided here are square-free.
        ensure(r)
        chain.append(primitive([-v for v in r]))
    def changes(x):
        sequence = [sum(v*x**j for j,v in enumerate(a)) for a in chain]
        ensure(sequence[0] > 0)
        signs = [v > 0 for v in sequence if v]
        return sum(a != b for a,b in zip(signs, signs[1:]))
    left, right = changes(-1), changes(1)
    ensure(left == right)
    return [left, right]


def check_dual(coef, lags, side):
    ensure(len(coef) == 8)
    def residual(x):
        q = sum(c*cos_poly(k, x) for c,k in zip(coef, lags))
        return side*((10000*x*x-4600*x+1973)*q-1444)
    p = interpolate([residual(x) for x in range(max(lags)+3)])
    return sturm_positive(p)


def determinant(rows):
    # Bareiss elimination with pivoting. Every division is exact.
    mat = [row[:] for row in rows]
    n, parity, last = len(mat), 1, 1
    for col in range(n-1):
        i = next((i for i in range(col,n) if mat[i][col]), None)
        if i is None:
            return 0
        if i != col:
            mat[i], mat[col] = mat[col], mat[i]
            parity = -parity
        pivot = mat[col][col]
        for i in range(col+1,n):
            for j in range(col+1,n):
                num = pivot*mat[i][j]-mat[i][col]*mat[col][j]
                mat[i][j], r = divmod(num, last)
                ensure(r == 0)
        last = pivot
    return parity*mat[-1][-1]


def solve(rows, rhs):
    aug = []
    for row, v in zip(rows, rhs):
        z = row+[v]
        den = lcm(*(w.denominator for w in z))
        aug.append([int(w*den) for w in z])
    n = len(rhs)
    ensure(len(aug)==n and all(len(row)==n+1 for row in aug))
    denom = determinant([row[:-1] for row in aug])
    ensure(denom != 0)
    sol = []
    for j in range(n):
        replaced = [row[:j]+[row[-1]]+row[j+1:n] for row in aug]
        sol.append(Q(determinant(replaced), denom))
    ensure(all(sum(c*v for c,v in zip(row, sol)) == y for row,y in zip(rows,rhs)))
    return sol


def atom_mean(xs, lags, y):
    ensure(len(xs)==len(set(xs))==8 and all(abs(x)<=1 for x in xs))
    mat = [[cos_poly(k, x) for x in xs] for k in lags]
    w = solve(mat, [y[k] for k in lags])
    ensure(sum(w)==1 and min(w)>=0)
    mean = sum(a*1444/(10000*x*x-4600*x+1973) for a,x in zip(w, xs))
    return mean, min(w)


def grid(n, sign):
    # Fourier averages on u**n = sign. No numerical trig or quadrature error.
    rows = [[0]*n for _ in range(n)]
    for k in range(n):
        for j, a in enumerate([2500,-2300,6973,-2300,2500], -2):
            carry, idx = divmod(k+j, n)
            rows[k][idx] += a*(sign if carry % 2 else 1)
    return solve(rows, [1444]+[0]*(n-1))


def excluded_gaps():
    c = Q(16,25)
    ensure(1-c-14*R > 0)
    g = grid(18, 1)
    gaps = {m: 2*c*abs(g[m]) for m in range(1,6)}
    gaps[7] = c*abs(grid(7,1)[0]-grid(7,-1)[0])
    ensure(min(gaps.values()) > TARGET)
    return gaps


def inspect(data):
    common = [Q(1)]+data["common"]
    ensure(len(common)==13 and all(abs(t)<=R for t in common[1:]))
    ensure(2*sum(map(abs,common[1:])) < 1)
    rounded = [Q(round(y*10**6),10**6) for y in common]
    ensure(all(abs(t)<=R for t in rounded[1:]) and 2*sum(map(abs,rounded[1:])) < 1)
    ensure(set(data["panels"]) == set(map(str,OTHERS)))
    upper, lower, grid_lower, results = {}, {}, {}, {}
    for j in OTHERS:
        lags = sorted(REQUIRED | {0,j})
        item = data["panels"][str(j)]
        lv = check_dual(item["low"], lags, -1)
        hv = check_dual(item["high"], lags, 1)
        gap = [u-l for u,l in zip(item["high"], item["low"])]
        upper[j] = max(gap[0]+sum(t*c for t,c in zip(point,gap[1:]))
                       for point in product([-R,R], repeat=7))
        minima = []
        for y, store in [(common,lower),(rounded,grid_lower)]:
            lo, hi = [atom_mean(xs, lags, y) for xs in item["atoms"]]
            store[j] = hi[0]-lo[0]
            minima.extend([lo[1],hi[1]])
            ensure(0 < store[j] <= upper[j] < TARGET)
        results[j] = dict(sturm_low=lv, sturm_high=hv, common_lower=floor10(lower[j]),
                          rounded_common_lower=floor10(grid_lower[j]),
                          uniform_upper=ceil10(upper[j]), min_mass_both=floor10(min(minima)))
    gaps = excluded_gaps()
    count = 0
    for panel in combinations(range(1,13),7):
        absent = REQUIRED.difference(panel)
        if absent:
            ensure(max(gaps[k] for k in absent)>TARGET)
            count += 1
        else:
            j, = set(panel)-REQUIRED
            ensure(upper[j]<TARGET)
    ensure(count==786)
    for lows in [lower,grid_lower]:
        ensure(min(lows.values()) == lows[9])
        ensure(min(v for j,v in lows.items() if j!=9) > upper[9])
        ensure(upper[9]-lows[9] < Q(1,10**7))
    ensure(lower[9] >= Q("0.0434430431") and upper[9] <= Q("0.0434431232"))
    return dict(units="1e-10 except Sturm counts and panel counts", panels=results,
                omitted_lag_gap_lower={k:floor10(g) for k,g in gaps.items()},
                excluded_panels=count, adaptive_lower=floor10(min(lower.values())),
                adaptive_fixed_gap_upper=ceil10(upper[9]-min(lower.values())),
                fixed_nine_upper=ceil10(upper[9]),
                rounded_adaptive_lower=floor10(min(grid_lower.values())),
                rounded_adaptive_fixed_gap_upper=ceil10(upper[9]-min(grid_lower.values())))


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/"aperture"/"certificate.json"
    with path.open(encoding="utf-8") as handle:
        raw = json.load(handle, parse_int=Q, parse_float=Q)
    print(json.dumps(inspect(raw), indent=2, sort_keys=True))
