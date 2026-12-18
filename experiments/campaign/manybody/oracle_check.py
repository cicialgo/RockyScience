"""Audit the public five-scan PQ05 teaching instrument.

Run python3 -ISB oracle_check.py /path/to/rockyscience-opensource
Only the public real-space solver and the instrument under test are imported.
The census, branch checks and transcript decoder use distinct calculations.
"""
from collections import defaultdict
from itertools import combinations, product
import json
from math import comb, floor, isfinite, log1p
from pathlib import Path
import runpy
import sys

CHANNELS = range(25)
MODELS = range(32)
SYMBOLS = range(32)
ALL = (1 << len(CHANNELS)) - 1
popcount = getattr(int, "bit_count", lambda value: bin(value).count("1"))


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def public_spectra(root):
    """Use the real block Jacobi solver without reading a simulated specimen."""
    source = root / "experiments/campaign/manybody/census.py"
    real = runpy.run_path(str(source))["independent"]
    values = [[8 * log1p(12 * v) for v in real(i)] for i in MODELS]
    require(all(len(r) == 25 for r in values), "incomplete spectrum")
    require(all(isfinite(v) and v >= 0 and abs(v - round(v)) > 3e-4
                for r in values for v in r), "unstable bin")
    return tuple(tuple(min(31, floor(v)) for v in r) for r in values)


def find_prefixes(rows):
    """Collect every feasible four-channel prefix via pairwise intersections.

    A distance of zero or one leaves at least one unspent substitution on
    an ambiguous branch. At distance two, radius-one balls share exactly
    two replies. On either reply a fifth channel must distinguish every
    pair sharing the reply. Larger distances impose no restriction.
    """
    masks = {(i, j): sum(1 << z for z in CHANNELS if rows[i][z] != rows[j][z])
             for i, j in combinations(MODELS, 2)}
    weak = sorted(set(masks.values()), key=popcount)
    tested = 0
    found = []
    for prefix in combinations(CHANNELS, 4):
        tested += 1
        used = sum(1 << z for z in prefix)
        if any(popcount(diff & used) < 2 for diff in weak):
            continue
        viable = {}
        for (i, j), diff in masks.items():
            if popcount(diff & used) != 2:
                continue
            for q in prefix:
                if (diff >> q) & 1:
                    reply = tuple(rows[j if z == q else i][z] for z in prefix)
                    viable[reply] = viable.get(reply, ALL ^ used) & diff
        if all(viable.values()):
            found.append(prefix)
    require(tested == comb(25, 4) and len(found) == 3, "four-channel census")
    return found


def neighbors(clean):
    """Generate the clean string and all distinct single substitutions."""
    yield clean
    for pos, current in enumerate(clean):
        for value in SYMBOLS:
            if value != current:
                yield clean[:pos] + (value,) + clean[pos + 1:]


def branches(rows, prefix):
    """Map each possible reply to the models and remaining error allowances."""
    answers = defaultdict(dict)
    for i, row in enumerate(rows):
        ideal = tuple(row[z] for z in prefix)
        for reply in neighbors(ideal):
            answers[reply][i] = reply == ideal
    return answers


def options(rows, prefix, survivors):
    """Brute-force all fifth readings and detect collisions locally."""
    if len(survivors) <= 1:
        return []
    out = []
    for q in CHANNELS:
        if q in prefix:
            continue
        decoded = {}
        for i, unspent in survivors.items():
            for value in SYMBOLS if unspent else (rows[i][q],):
                decoded.setdefault(value, set()).add(i)
        if all(len(bucket) == 1 for bucket in decoded.values()):
            out.append(q)
    return out


def observations(prefix, codes):
    require(len(prefix) == len(codes), "mismatched observations")
    return [dict(q=j // 5, band=j % 5, code=v) for j, v in zip(prefix, codes)]


def check(evaluate, prefix, codes, survivors, safe):
    status = ("inconsistent" if not survivors else "identified" if len(survivors) == 1
              else "continue" if safe else "unresolved")
    result = evaluate(observations(prefix, codes))
    where = (prefix, codes)
    require(result["status"] == status, ("status", where))
    require(result["remaining_scans"] == 5 - len(prefix), ("budget", where))
    require(result["safe_suffix_count"] == len(safe), ("suffix count", where))
    clean = sorted(i for i in survivors if survivors[i])
    for key, expected in (("candidates", sorted(survivors)), ("safe_next", safe),
                          ("compatible_without_error", clean), ("example_suffix", safe[:1])):
        got = result[key]
        require(type(got) is list and all(type(z) is int for z in got)
                and got == expected, (key, where))
    return result["safe_next"]


def check_commands(evaluate, prefix, reply, options):
    """Test the bit interface for all two-channel menus on a given history."""
    data = observations(prefix, reply)
    count = 0
    for pair in combinations([z for z in CHANNELS if z not in prefix], 2):
        bits = [b for b, channel in enumerate(pair) if channel in options]
        got = evaluate(data, [[pair[0]], [pair[1]]])
        require(got["usable_bits"] == bits, "command eligibility")
        require(got["command_bit"] == (bits[0] if bits else None), "command index")
        expected = [pair[bits[0]]] if bits else []
        require(got["selected_suffix"] == expected, "command selection")
        count += 1
    require(count == comb(21, 2), "incomplete command coverage")
    return count


def certify(rows, prefix, evaluate):
    """First enumerate every branch, then replay all five-step experiments."""
    states = branches(rows, prefix)
    chosen = {}
    needed = feasible = unsafe = commands = 0
    common = set(CHANNELS) - set(prefix)
    for reply, possible in states.items():
        allowed = options(rows, prefix, possible)
        got = check(evaluate, prefix, reply, possible, allowed)
        if len(possible) > 1:
            require(got, "no safe continuation")
            commands += check_commands(evaluate, prefix, reply, allowed)
            common.intersection_update(got)
            needed += 1
            feasible += len(got)
            unsafe += 21 - len(got)
            chosen[reply] = got[0]
        else:
            # For exact five-scan comparisons, complete even a resolved history.
            chosen[reply] = next(q for q in CHANNELS if q not in prefix)
    require(needed and not common, "a fixed fifth channel suffices")

    seen = set()
    for m, row in enumerate(rows):
        clean = tuple(row[q] for q in prefix)
        for reply in neighbors(clean):
            last = chosen[reply]
            for value in SYMBOLS if reply == clean else (row[last],):
                result = reply + (value,)
                require(result not in seen, "model or corruption collision")
                seen.add(result)
                check(evaluate, prefix + (last,), result, {m: result == clean + (row[last],)}, [])
    require(len(seen) == 32 * (1 + 5 * 31), "transcript coverage")
    return dict(prefix=prefix, branches=len(states), ambiguous=needed,
                admissible_options=feasible, rejected_options=unsafe,
                command_checks=commands, common_fifth=len(common), transcripts=len(seen))


def controls(rows, evaluate):
    """Check ambiguous input, impossible evidence and an unsafe fifth scan."""
    kinds = set()
    for prefix in combinations(CHANNELS, 4):
        states = branches(rows, prefix)
        if "impossible" not in kinds:
            impossible = next(r for r in product(SYMBOLS, repeat=4) if r not in states)
            check(evaluate, prefix, impossible, {}, [])
            kinds.add("impossible")
        for reply, viable in states.items():
            if len(viable) < 2:
                continue
            case = ("multiple_clean" if sum(viable.values()) >= 2 else
                    "one_clean" if any(viable.values()) else "all_spent")
            if case in kinds:
                continue
            safe = options(rows, prefix, viable)
            if safe:
                continue
            check(evaluate, prefix, reply, viable, [])
            kinds.add(case)
            fifth = next(q for q in CHANNELS if q not in prefix)
            for v in SYMBOLS:
                consistent = {i: unspent and rows[i][fifth] == v for i, unspent in viable.items()
                              if unspent or rows[i][fifth] == v}
                if len(consistent) > 1:
                    check(evaluate, prefix + (fifth,), reply + (v,), consistent, [])
                    kinds.add("ambiguous_fifth")
                    break
            if len(kinds) == 5:
                return sorted(kinds)
    raise AssertionError("incomplete negative controls")


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    root = Path(sys.argv[1]).resolve(strict=True)
    rows = public_spectra(root)
    prefixes = find_prefixes(rows)
    sys.path.insert(0, str(root))
    from rockyscience.observability.feedback import evaluate
    checks = [certify(rows, p, evaluate) for p in prefixes]
    print(json.dumps(dict(prefixes_tested=comb(25, 4), valid=checks,
                          total_transcripts=sum(x["transcripts"] for x in checks),
                          total_command_checks=sum(x["command_checks"] for x in checks),
                          controls=controls(rows, evaluate)), indent=2))


if __name__ == "__main__":
    main()
