"""Public synthetic XXZ experiment with one error and a single return command."""
from functools import lru_cache
from itertools import combinations

from .manybody import _pq_code

CHANNELS = tuple(range(25))
_popcount = getattr(int, "bit_count", lambda x: bin(x).count("1"))


@lru_cache(maxsize=1)
def _spectra():
    return tuple(tuple(_pq_code(k, *divmod(j, 5)) for j in CHANNELS) for k in range(32))


def _integer(x, maximum):
    return type(x) is int and 0 <= x <= maximum


def _inputs(readings, menu):
    if type(readings) is not list or not 1 <= len(readings) <= 5:
        raise ValueError("Supply one through five detector readings.")
    used = {}
    for r in readings:
        if (type(r) is not dict or set(r) != {"q", "band", "code"}
                or not _integer(r["q"], 4) or not _integer(r["band"], 4)
                or not _integer(r["code"], 31)):
            raise ValueError("Use integer q and band in 0..4 and code in 0..31.")
        j = 5 * r["q"] + r["band"]
        if j in used:
            raise ValueError("Each reading needs a different channel.")
        used[j] = r["code"]
    if menu is None:
        return used, None
    left = 5 - len(used)
    if type(menu) is not list or len(menu) != 2 or not left:
        raise ValueError("Provide two suffixes before the fifth reading.")
    branches = []
    for sequence in menu:
        if (type(sequence) is not list or len(sequence) != left
                or not all(_integer(j, 24) for j in sequence)
                or len(set(sequence)) != left or set(sequence).intersection(used)):
            raise ValueError(f"Each branch needs {left} distinct unused channels from 0 through 24.")
        branches.append(tuple(sorted(sequence)))
    if branches[0] == branches[1]:
        raise ValueError("The two suffixes must differ as sets.")
    return used, branches


def _suffixes(spectra, used, costs):
    """Find fixed second batches that separate every surviving error ball."""
    n = 5 - len(used)
    free = [j for j in CHANNELS if j not in used]
    # A pair with prefix costs x,y has radii 1-x,1-y. Disjointness requires
    # a center distance of at least 3-x-y. An impossible pair ends the search.
    constraints = {}
    for a, b in combinations(costs, 2):
        needed = 3 - costs[a] - costs[b]
        if needed > n:
            return
        different = sum(1 << j for j in free if spectra[a][j] != spectra[b][j])
        if _popcount(different) < needed:
            return
        constraints[different] = max(needed, constraints.get(different, 0))
    tests = sorted(constraints.items(), key=lambda item: _popcount(item[0]) - item[1])
    for seq in combinations(free, n):
        mask = sum(1 << j for j in seq)
        if all(_popcount(mask & diff) >= threshold for diff, threshold in tests):
            yield seq


def evaluate(readings, menu=None):
    """Assess one observed history. A viable suffix here need not work for other histories."""
    used, branches = _inputs(readings, menu)
    spectra = _spectra()
    costs = {}
    for k, codes in enumerate(spectra):
        mismatches = sum(codes[j] != value for j, value in used.items())
        if mismatches <= 1:
            costs[k] = mismatches

    result = dict(candidates=list(costs), remaining_scans=5-len(used),
                  compatible_without_error=[k for k in costs if costs[k] == 0],
                  safe_next=[], safe_suffix_count=0, example_suffix=[])
    if not costs:
        result["status"] = "inconsistent"
    elif len(costs) == 1:
        result["status"] = "identified"
    else:
        safe = set()
        for seq in _suffixes(spectra, used, costs):
            if not result["example_suffix"]:
                result["example_suffix"] = list(seq)
            result["safe_suffix_count"] += 1
            safe.update(seq)
        result["safe_next"] = sorted(safe)
        result["status"] = "continue" if safe else "unresolved"

    if branches is not None:
        usable = []
        if len(costs) > 1:
            for bit, seq in enumerate(branches):
                if all(sum(spectra[a][j] != spectra[b][j] for j in seq)
                       >= 3 - costs[a] - costs[b] for a, b in combinations(costs, 2)):
                    usable.append(bit)
        result.update(usable_bits=usable, command_bit=usable[0] if usable else None,
                      selected_suffix=list(branches[usable[0]]) if usable else [])
    return result


def examples():
    """Two synthetic histories on the same four channels, generated for teaching."""
    import json
    lines = [
        "PQ05  |  one return bit  |  synthetic experiment after the study",
        "Try both histories below. Each code is in 0..31. Channel number = 5*q + band.",
        "A single wrong code is allowed. Bit 0 selects channels 5 and 12. Bit 1 selects 14 and 17.",
        "The decoder keeps all readings. Only the branch index costs one bit.",
    ]
    for values in [(5, 10, 20), (5, 10, 11)]:
        row = [dict(q=j//5, band=j%5, code=v) for j, v in zip((6, 11, 16), values)]
        data = dict(feedback=row, menu=[[5, 12], [14, 17]])
        lines.append("design PQ05 " + json.dumps(data, separators=(",", ":")))
    lines.append("To decode, remove menu and append both remaining readings to feedback.")
    lines.append("For this example use codes 5, 9 on the first branch or 11, 12 on the second.")
    return "\n".join(lines)
