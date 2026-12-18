"""Public eight-spin ring. No instance data or external dependencies."""
from functools import lru_cache
from itertools import combinations, product
from math import cos, exp, fsum, sin

PAIRS = tuple(combinations(range(8), 2))
SCANS = tuple(range(16))
BUDGET = 6


def require(test, message):
    if not test:
        raise ValueError(message)


def scan_id(d):
    require(type(d) is int and d in SCANS, "Choose an integer scan from 0 to 15.")
    return d


def pair_id(value):
    require(type(value) in (list, tuple) and len(value) == 2
            and all(type(t) is int for t in value) and tuple(value) in PAIRS,
            "Use two increasing integer bond IDs from 0 to 7.")
    return PAIRS.index(tuple(value))


def specimen(obj):
    index = pair_id(obj.get("pair", [0, 1]))
    fault = obj.get("fault")
    if fault is not None:
        require(type(fault) is list and len(fault) == 2 and type(fault[1]) is int
                and fault[1] in (1, 2), "Use null or [scan,shift] with shift 1 or 2.")
        fault = scan_id(fault[0]), fault[1]
    return index, fault


@lru_cache(maxsize=16)
def _column(d):
    h = [.55*sin(1.7*(d+1)*(j+1)) + .30*cos(.41*(d+3)*(2*j+1)) for j in range(8)]
    k = [cos(.93*(d+2)*(j+3)) for j in range(8)]
    terms = []
    for spin in product((-1, 1), repeat=8):
        edges = tuple(spin[j]*spin[(j+1) % 8] for j in range(8))
        pickup = fsum(x*y for x, y in zip(spin, k))
        base = fsum(x*y for x, y in zip(spin, h)) + .71*sum(edges)
        terms.append((edges, pickup, base))
    moments = []
    for a, b in PAIRS:
        # Replace the two positive bonds, .71 -> -.53, in the log weight.
        weights = [(exp(v-1.24*(edges[a]+edges[b])), u) for edges, u, v in terms]
        partition = fsum(w for w, _ in weights)
        mean = fsum(w*u for w, u in weights)/partition
        variance = fsum(w*(u-mean)**2 for w, u in weights)/partition
        moments.append((mean, variance))
    baseline = fsum(x for x, _ in moments)/len(moments)
    return tuple((x, y, x-baseline, 0 if x-baseline <= -.32 else 2 if x-baseline > .32 else 1)
                 for x, y in moments)


def moments(pair, scan):
    m, v, c, b = _column(scan_id(scan))[pair_id(pair)]
    return dict(mean=m, variance=v, contrast=c, nominal=b)


@lru_cache(maxsize=1)
def words():
    return tuple(tuple(_column(d)[i][-1] for d in SCANS) for i in range(len(PAIRS)))


def reading(index, fault, scan):
    shift = fault[1] if fault and fault[0] == scan else 0
    return (words()[index][scan] + shift) % 3


def possible(trace):
    return [list(pair) for pair, word in zip(PAIRS, words())
            if sum(word[d] != b for d, b in trace) <= 1]
