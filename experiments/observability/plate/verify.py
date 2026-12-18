"""Second geometric census and numerical audit, without importing a simulator."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import study


def require(ok, message):
    if not ok:
        raise ArithmeticError(message)


def trace(d, j):
    # Work in units of 1/32. Start on the left edge, then mirror and transpose.
    a = 4 + 8*(d % 4)
    delta = 9 + 2*j - a
    cuts = {F(k, 4) for k in range(5)}
    cuts.update(v for v in (F(8*k-a, delta) for k in range(1, 4)) if 0 < v < 1)
    points = sorted(cuts)
    direction = d//4 % 4
    spans = [F(0)]*16
    for x, y in zip(points, points[1:]):
        t = (x+y)/2
        col, row = int(4*t), int((a + t*delta)/8)
        if direction >= 2:
            col = 3-col
        if direction % 2:
            col, row = row, col
        spans[4*row+col] += y-x
    return (delta, 32, spans) if direction % 2 else (32, delta, spans)


def census():
    # Pack 16 cell hit counts into one integer, with six bits per cell. No cell
    # has more than 6*8 = 48 hits, so ordinary addition cannot carry between cells.
    fans = []
    for d in range(32):
        hits = 0
        for j in range(8):
            dx, dy, spans = trace(d, j)
            u, length2, other = study.geometry(d, j)
            require(spans == other and u == F(dx*dx, dx*dx+dy*dy) and
                    length2 == F(dx*dx+dy*dy, 1024), "path mismatch")
            hits += sum(1 << (6*i) for i, x in enumerate(spans) if x > 0)
        fans.append(hits)
    low = sum(1 << (6*i) for i in range(16))
    counts = [0, 0, 0]
    for selected in combinations(fans, 6):
        p = sum(selected)
        high = (p >> 1 | p >> 2 | p >> 3 | p >> 4 | p >> 5) & low
        idx = 2 if high == low else int(((p & low) | high) == low)
        counts[idx] += 1
    return counts


def dot(x, y):
    return math.fsum(a*b for a, b in zip(x, y))


def basis():
    # Six clock-free channels from discrete orthogonal polynomials of degree 2..7.
    vectors = []
    for k in range(8):
        row = [F(j**k) for j in range(8)]
        for v in vectors:
            factor = sum(x*y for x, y in zip(v, row))/sum(x*x for x in v)
            row = [x-factor*y for x, y in zip(row, v)]
        vectors.append(row)
    return [[float(x)/math.hypot(*v) for x in v] for v in vectors[2:]]


def tangent(d, j):
    dx, dy, spans = trace(d, j)
    s = math.hypot(dx, dy)
    x, y = (dx/s)**2, (dy/s)**2
    a, b = 4*x + y, x + 3.7*y
    gap = math.hypot(a-b, 4.24*dx*dy/s**2)
    branch = 1 if d < 16 else -1
    speed2 = (a+b+branch*gap)/2
    c = branch*(a-b)/gap
    slopes = x*(1+c), y*(1-c)
    return [-s/128*float(f)*m/speed2**1.5 for m in slopes for f in spans]


def information(d, contrasts):
    raw = [tangent(d, j) for j in range(8)]
    columns = [[dot(v, w) for w in contrasts] for v in zip(*raw)]
    return [[dot(x, y) for y in columns] for x in columns]


def audit(panel, infos):
    mats = [infos[i] for i in panel]
    a = [[sum(c) for c in zip(*rows)] for rows in zip(*mats)]
    available = list(range(32))
    cutoff = max(1e-18, 1e-12*max(row[i] for i, row in enumerate(a)))
    factors = []
    # Eliminate the largest available diagonal using a Schur complement. The
    # active submatrix is stored under its original column labels throughout.
    while available:
        p = max(available, key=lambda i: a[i][i])
        if a[p][p] <= cutoff:
            return 32-len(available), None
        inv = 1/a[p][p]
        available.remove(p)
        v = [inv*x for x in a[p]]
        factors.append((p, inv, v))
        for i in available:
            row = a[i]
            coef = row[p]
            for j in available:
                row[j] -= coef*v[j]
    # Undo each step with the block inverse formula.
    cov = [[0.]*32 for _ in range(32)]
    for p, inv, v in reversed(factors):
        for i in available:
            cov[p][i] = cov[i][p] = -math.fsum(cov[i][j]*v[j] for j in available)
        cov[p][p] = inv - math.fsum(v[i]*cov[p][i] for i in available)
        available.append(p)
    return 32, math.sqrt(max(row[i] for i, row in enumerate(cov)))


def main():
    recorded = json.loads((ROOT / "results.json").read_text(encoding="ascii"))
    structural = study.structural()
    counts = census()
    require(counts == [structural["missed_cell"], structural["all_hit_but_one_ray_somewhere"],
                       structural["passes_screen"]], "structural census")
    print("Exact cell counts verified", counts)
    # Check lexicographic selection against direct enumeration.
    sampled = list(study.sample())
    wanted = set(sampled)
    positions = {panel: rank for rank, panel in enumerate(combinations(range(32), 6))
                 if panel in wanted}
    selected = {}
    i = 0
    while len(selected) < len(sampled):
        raw = sha256(f"plate-v1/{i}".encode()).hexdigest()[:16]
        i += 1
        val = int(raw, 16)
        if val // study.COUNT < (1 << 64) // study.COUNT:
            selected[val % study.COUNT] = None
    require([positions[p] for p in sampled] == list(selected), "sample order")
    contrasts = basis()
    matrices = [information(d, contrasts) for d in range(32)]
    largest = 0.
    rows = []
    for panel, rank, gain in study.records():
        rank2, other = audit(panel, matrices)
        require(rank == rank2, ("rank", panel, rank, rank2))
        if rank == 32:
            largest = max(largest, abs(other/gain-1))
            require((gain <= 400000) == (other <= 400000), ("noise classification", panel))
        rows.append((panel, rank, gain))
    print("Maximum relative gain difference", largest)
    require(largest < .001, "projected numerical disagreement")
    require(study.summary(rows, structural) == recorded, "published results")
    print("Verified all 2,048 ranks and noise classifications.")


if __name__ == "__main__":
    main()
