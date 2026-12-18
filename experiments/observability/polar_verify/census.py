"""Independent census via single-frame fibers and explicit symplectic maps."""
from itertools import product
from pathlib import Path
import json
import runpy

geometry = runpy.run_path(str(Path(__file__).resolve().with_name("verify.py")))
labels = geometry["POINTS"]
commuting = geometry["commuting"]
catalog = geometry["frames"]()
frames = list(catalog)
assert list(catalog.values()) == sorted(catalog.values())
index = {L: i for i, L in enumerate(frames)}
base = frozenset(range(1, 8))
assert frames[0] == base
pop = getattr(int, "bit_count", lambda k: bin(k).count("1"))


def base_fiber():
    # Every point outside base must appear exactly once. Each point of base
    # must appear twice. The base itself has no external point, so defer it.
    inside = [sum(1 << p for p in L & base) for L in frames]
    external = [sum(1 << p for p in L - base) for L in frames]
    containing = [sum(1 << i for i,L in enumerate(frames) if p in L) for p in range(64)]
    conflict = [sum(1 << j for j,v in enumerate(external) if u & v) for u in external]
    block = [sum(1 << i for i,u in enumerate(inside) if key & u) for key in range(256)]
    wanted = inside[0]
    assert all(pop(x) in (4,6,7) for x in external[1:])

    def visit(holes, size, permitted, used, repeated, path):
        depth = len(path)
        if not holes:
            if depth == 9 and used == wanted and not repeated:
                yield tuple(sorted(path + (0,)))
            if depth == 10 and repeated == wanted:
                yield tuple(sorted(path))
            return
        if size > 7*(10-depth) or size < 4*(9-depth):
            return
        # A partition chooses exactly one frame through the least missing point.
        options = permitted & containing[(holes & -holes).bit_length()-1]
        while options:
            bit = options & -options
            options ^= bit
            i = bit.bit_length()-1
            outside, inner = external[i], inside[i]
            overlaps = inner & used
            keep = permitted & ~conflict[i] & ~block[overlaps]
            yield from visit(holes ^ outside, size - pop(outside), keep,
                             used | inner, repeated | overlaps, path+(i,))
    rest = sum(1 << p for p in labels if p not in base)
    yield from visit(rest, 56, (1 << 135)-2, 0, 0, ())


def transport(target):
    # Complete the target's lexicographic basis to a symplectic basis.
    first = catalog[target]
    dual = []
    for i in range(3):
        z = next(p for p in labels if all(commuting(p,v) == (i != j)
                                         for j,v in enumerate(first))
                 and all(commuting(p,w) for w in dual))
        dual.append(z)
    basis = first + tuple(dual)
    T = [0]
    for p in labels:
        lo = p & -p
        T.append(T[p ^ lo] ^ basis[lo.bit_length()-1])
    assert len(set(T)) == 64
    assert frozenset(T[p] for p in base) == target
    assert all(commuting(T[p],T[q]) == commuting(p,q) for p in labels for q in labels)
    pi = [index[frozenset(T[p] for p in L)] for L in frames]
    assert len(set(pi)) == 135
    return T, pi


def masks():
    out = []
    for i,L in enumerate(frames):
        b = catalog[L]
        u,v,w = (b[j%3] for j in range(i,i+3))
        gens = [u ^ v if i%2 else u, v ^ w if i%5 == 0 else v, w]
        d = {}
        for bits in product((0,1), repeat=3):
            p = 0
            for g, bit in zip(gens,bits):
                if bit:
                    p ^= g
            if p:
                d[p] = bits
        assert d.keys() == L
        out.append(d)
    return out


def paired_frames(seq):
    assert len(seq) == len(set(seq)) == 10
    members = {p:[i for i in seq if p in frames[i]] for p in labels}
    assert all(len(v) == 1 + (p in base) for p,v in members.items())
    return tuple(tuple(members[p]) for p in range(1,8))


def grade(mask_rows, pairs):
    # M has diagonal a,b,c and upper triangular entries d,e,f.
    a = b = c = d = e = f = 0
    for lookup,(j,k) in zip(mask_rows,pairs):
        u,v,w = lookup[j]
        l,m,n = lookup[k]
        x,y,z = u-l,v-m,w-n
        a += x*x
        b += y*y
        c += z*z
        d += x*y
        e += x*z
        f += y*z
    det = a*b*c + 2*d*e*f - a*f*f - b*e*e - c*d*d
    trace_adj = a*b + a*c + b*c - d*d - e*e - f*f
    assert det >= 0 and trace_adj >= 0
    if det:
        return 3, 50*trace_adj <= 49*det, 50*trace_adj == 49*det
    return (2 if trace_adj else int(a+b+c>0)),False,False


def census():
    fiber = list(base_fiber())
    assert len(fiber) == len(set(fiber))
    design = [(int(0 in plan), paired_frames(plan)) for plan in fiber]
    wires = masks()

    def empty():
        return dict(covers=0, gain_rank=[0,0,0,0], precision_met=0, on_boundary=0)
    by_type = [empty(), empty()]
    combined = empty()
    for target in frames:
        T, pi = transport(target)
        # Recompute mask coordinates in the fixed catalog after transporting
        # the frame. The symplectic map need not preserve detector wiring.
        rows = [[wires[pi[i]].get(T[p]) for i in range(135)] for p in range(1,8)]
        for selected,pairs in design:
            rank,passes,boundary = grade(rows,pairs)
            for count in (combined,by_type[selected]):
                count['covers'] += 1
                count['gain_rank'][rank] += 1
                count['precision_met'] += int(passes)
                count['on_boundary'] += int(boundary)
    assert combined['covers'] == 135*len(fiber)
    return dict(covers_per_repeated_frame=len(fiber), combined=combined,
                repeated_frame_absent=by_type[0],repeated_frame_present=by_type[1])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Please enable assertions.")
    print(json.dumps(census(),indent=2))
