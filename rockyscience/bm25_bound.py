"""Conservative abstention for two questions when the BM25 pool grows.

Only visible frequencies and lengths are accepted. Unread passages remain
unconstrained. See RESCORING.md for the scoring convention and limitations.
"""
from fractions import Fraction
from functools import lru_cache


_UNIT = 1 << 44
# A guard band for the historical float replay. Soundness of the interval
# arithmetic itself refers to the real-valued formula, not every libm.
_PAD = (_UNIT**2 + 10**9 - 1) // 10**9


def _series(y):
    z = (y - 1) / (y + 1)
    lower = 2 * sum(z**k / k for k in range(1, 33, 2))
    return lower, lower + 2 * z**33 / (33 * (1 - z*z))


_LOG2 = _series(Fraction(2))


@lru_cache(maxsize=1024)
def _idf(n, df):
    """Outward-rounded bounds on log(2(N+1)/(2df+1)), in units of 2^-44."""
    y, k = Fraction(2*(n+1), 2*df+1), 0
    while y >= 2:
        k += 1
        y /= 2
    a, b = _series(y)
    return (int((a + k*_LOG2[0])*_UNIT), -(-(b + k*_LOG2[1])*_UNIT // 1))


@lru_cache(maxsize=32768)
def _tf(f, length, n, den, step):
    """Integer endpoints of the scaled saturation factor on one interval."""
    base = (10*f + 3)*den
    slope = 9 * length * n
    top = _UNIT * 22 * f * den
    return top // (base + slope*(step+1)), -(-top // (base + slope*step))


@lru_cache(maxsize=2048)
def _options(lengths, terms, unseen, cutoff, bins):
    """Possible visible winners by bin, independent of paper membership."""
    n = len(lengths) + unseen
    den = sum(lengths) * bins
    active = []
    for term in terms:
        df = sum(f > 0 for f in term)
        if df:
            active.append((_idf(n, df + unseen)[0], _idf(n, df)[1], term))
    result = []
    for step in range(bins):
        bounds = [(a, b, [_tf(f, length, n, den, step)
                           for length, f in zip(lengths, term)], term)
                  for a, b, term in active]
        possible = []
        for i, length in enumerate(lengths):
            for j, other in enumerate(lengths):
                if i == j:
                    continue
                upper = 0
                for a, b, tf, term in bounds:
                    if length == other and term[i] == term[j]:
                        continue
                    difference = tf[i][1] - tf[j][0]
                    upper += difference * (b if difference >= 0 else a)
                if upper < cutoff:
                    break
            else:
                possible.append(i)
        result.append(tuple(possible))
    return tuple(result)


def _list(v, minimum, maximum):
    if type(v) is not list or not minimum <= len(v) <= maximum:
        raise ValueError("Invalid array size for BM25.")
    return v


def _integer(v, lo, hi):
    if type(v) is not int or not lo <= v <= hi:
        raise ValueError("Invalid BM25 integer.")
    return v


def _match(left, right, unseen):
    if unseen >= 2:
        return True
    if unseen == 1:
        return bool(left or right)
    return bool(left and right and len(left | right) >= 2)


def bm25_stop(request):
    """Certify that no single paper can supply two distinct final winners."""
    keys = {"op", "visible", "unread", "lengths", "queries", "margin"}
    if (type(request) is not dict or set(request) not in (keys, keys | {"bins"})
            or request["op"] != "bm25_stop"):
        raise ValueError("Expected only BM25 public view fields.")
    bins = request.get("bins", 64)
    if type(bins) is not int or bins not in (1, 4, 16, 64):
        raise ValueError("Choose 1, 4, 16 or 64 subdivisions.")
    margin = request["margin"]
    if type(margin) not in (int, float) or not 0 <= margin <= 10**6:
        raise ValueError("A finite nonnegative raw score margin is required.")
    cutoff = int(Fraction(margin) * _UNIT**2) - _PAD
    unread = tuple(_integer(u, 0, 32) for u in _list(request["unread"], 1, 16))
    lengths = tuple(_integer(d, 1, 10**7) for d in _list(request["lengths"], 1, 16))
    m = len(lengths)
    if m + sum(unread) > 32:
        raise ValueError("At most 32 passages.")
    visible = tuple(_integer(p, 0, len(unread)-1) for p in _list(request["visible"], m, m))
    queries = [tuple(tuple(_integer(f, 0, d) for f, d in zip(_list(term, m, m), lengths))
                     for term in _list(q, 1, 32)) for q in _list(request["queries"], 2, 2)]
    tables = [_options(lengths, q, sum(unread), cutoff, bins) for q in queries]
    possible_bins = 0
    for left, right in zip(*tables):
        if any(_match({i for i in left if visible[i] == p},
                      {j for j in right if visible[j] == p}, u)
               for p, u in enumerate(unread)):
            possible_bins += 1
    return {"certified_abstain": possible_bins == 0, "bins": bins,
            "unresolved_bins": possible_bins, "remaining": sum(unread)}
