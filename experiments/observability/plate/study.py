"""Finite aperture study. Run with Python 3.10+ using only the standard library."""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations
import json
import math

COUNT = math.comb(32, 6)
SIZE = 2048
NOISE = 1e-8
CAP = .004


def require(ok, message):
    if not ok:
        raise ArithmeticError(message)


def sample():
    """Unbiased integer reduction, then lexicographic unranking without replacement."""
    used = set()
    counter = 0
    limit = ((1 << 64)//COUNT)*COUNT
    while len(used) < SIZE:
        draw = sha256(("plate-v1/" + str(counter)).encode("ascii")).digest()
        counter += 1
        number = int.from_bytes(draw[:8], "big")
        rank = number % COUNT
        if number >= limit or rank in used:
            continue
        used.add(rank)
        panel = []
        for i in range(32):
            width = math.comb(31-i, 5-len(panel))
            if rank < width:
                panel.append(i)
                if len(panel) == 6:
                    break
            else:
                rank -= width
        require(len(panel) == 6 and rank == 0, "combination rank")
        yield tuple(panel)


def geometry(d, j):
    """Clip the ray to each cell using exact rational parameter intervals."""
    a, b = F(2 + 4*(d % 4), 16), F(9 + 2*j, 32)
    origin, end = [((0, a), (1, b)), ((a, 0), (b, 1)),
                   ((1, a), (0, b)), ((a, 1), (b, 0))][d//4 % 4]
    dx, dy = (v-u for u, v in zip(origin, end))
    norm2 = dx*dx + dy*dy
    lengths = []
    for i in range(16):
        row, col = divmod(i, 4)
        lo, hi = F(0), F(1)
        for x, shift, cell in zip(origin, (dx, dy), (col, row)):
            u = (F(cell, 4) - x) / shift
            v = (F(cell+1, 4) - x) / shift
            lo, hi = max(lo, min(u, v)), min(hi, max(u, v))
        lengths.append(max(F(0), hi-lo))
    require(sum(lengths) == 1, "ray length")
    return dx*dx/norm2, norm2, lengths


def footprints():
    """One bit per distinct pair of polarization and squared horizontal direction."""
    fans = []
    labels = {}
    for d in range(32):
        counts, modes = [0]*16, [0]*16
        for j in range(8):
            p2, _, cells = geometry(d, j)
            bit = 1 << labels.setdefault((d//16, p2), len(labels))
            for i, amount in enumerate(cells):
                if amount:
                    counts[i] += 1
                    modes[i] |= bit
        once, twice = [sum(1 << i for i, count in enumerate(counts) if count >= k)
                       for k in (1, 2)]
        fans.append((once, twice, modes))
    return fans


def structural():
    fans = footprints()
    out = dict(missed_cell=0, all_hit_but_one_ray_somewhere=0,
               all_twice_but_single_mode_direction_somewhere=0, passes_screen=0)
    for panel in combinations(fans, 6):
        once = twice = 0
        for covered, multiple, _ in panel:
            twice |= multiple | (once & covered)
            once |= covered
        if once != 65535:
            out["missed_cell"] += 1
        elif twice != 65535:
            out["all_hit_but_one_ray_somewhere"] += 1
        else:
            a, b, c, d, e, f = (fan[2] for fan in panel)
            if any((x | y | z | u | v | w).bit_count() < 2
                   for x, y, z, u, v, w in zip(a, b, c, d, e, f)):
                out["all_twice_but_single_mode_direction_somewhere"] += 1
            else:
                out["passes_screen"] += 1
    require(sum(out.values()) == COUNT, "exhaustive count")
    return out


def sensitivities(d):
    """Implicit differentiation of the characteristic polynomial at the uniform plate."""
    rows = []
    for j in range(8):
        u, norm2, cells = geometry(d, j)
        v = 1-u
        a, b = 4*u+v, u+F(37, 10)*v
        trace = a+b
        det = a*b - F(53, 25)**2*u*v
        fast = .5*(float(trace) + math.sqrt(trace**2 - 4*det))
        eig = fast if d < 16 else float(det)/fast
        scale = -.5*math.sqrt(norm2)/(eig**1.5*(2*eig-float(trace)))
        dx = scale*float(u)*(eig-float(b))
        dy = scale*float(v)*(eig-float(a))
        rows.append([coef*float(segment) for coef in (dx, dy) for segment in cells])
    def remove_clocks(v):
        offset = math.fsum(v)/8
        drift = math.fsum(x*(2*k-7) for k, x in enumerate(v))/168
        return [x-offset-drift*(2*k-7) for k, x in enumerate(v)]
    return [remove_clocks(v) for v in zip(*rows)]


def qr(panel, fans):
    """Direct column-pivoted Householder QR, with no formation of normal equations."""
    columns = [sum((fans[d][j] for d in panel), []) for j in range(32)]
    cutoff = max(1e-9, 1e-6*max(math.hypot(*c) for c in columns))
    for k in range(32):
        p = max(range(k, 32), key=lambda j: math.hypot(*columns[j][k:]))
        columns[k], columns[p] = columns[p], columns[k]
        v = columns[k][k:]
        norm = math.hypot(*v)
        if norm <= cutoff:
            return k, None
        v[0] += math.copysign(norm, v[0])
        fac = 2 / sum(t*t for t in v)
        for col in columns[k:]:
            step = fac * sum(a*b for a, b in zip(v, col[k:]))
            col[k:] = [b - step*a for a, b in zip(v, col[k:])]
    # Solve R-transpose x = e_i for each column in the new order.
    peak = 0.
    for i in range(32):
        x = [0.]*32
        for j in range(i, 32):
            x[j] = ((j == i)-sum(a*b for a, b in zip(columns[j][i:j], x[i:j])))/columns[j][j]
        peak = max(peak, math.hypot(*x))
    return 32, peak


def records():
    fans = [sensitivities(d) for d in range(32)]
    for panel in sample():
        rank, gain = qr(panel, fans)
        yield panel, rank, gain


def summary(rows, screen):
    rows = list(rows)
    full = sorted((g, p) for p, r, g in rows if r == 32)
    accepted = [(g, p) for g, p in full if NOISE*g <= CAP]
    require(len(rows) == len(set(p for p, _, _ in rows)) == SIZE, "sample length")
    def show(row):
        gain, panel = row
        return dict(scans=list(panel), peak_se=f"{gain*NOISE:.7g}")
    def quantile(frac):
        return show(full[math.ceil(frac*len(full))-1])
    digest = sha256()
    for panel, rank, gain in rows:
        digest.update(bytes((*panel, rank, int(gain is not None and NOISE*gain <= CAP))))
    return dict(total=COUNT, exhaustive_screen=screen, sample_size=len(rows),
                rank_histogram={str(k): v for k, v in sorted(Counter(r for p, r, g in rows).items())},
                full_rank=len(full), within_cap=len(accepted),
                full_rank_nearest_rank_percentiles={str(q): quantile(q/100) for q in (10, 50, 90)},
                best_in_sample=show(full[0]), closest_below_cap=show(accepted[-1]),
                closest_above_cap=show(full[len(accepted)]),
                sampled_panels_ranks_and_acceptance_sha256=digest.hexdigest())


if __name__ == "__main__":
    print(json.dumps(summary(records(), structural()), indent=2, sort_keys=True))
