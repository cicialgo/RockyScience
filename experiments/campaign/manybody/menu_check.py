"""Independent census of prearranged fifth scans for the public PQ05 model.

Run python3 -ISB menu_check.py /path/to/rockyscience-opensource

Four fixed distinct settings are followed by one unused setting. A controller
with the four readings sends an index into the prearranged menu. The decoder
retains the readings. Only the detector can make an error, at most one
substitution in five readings. Communication of the index is reliable.

This program uses the public real-space spectral calculation, with no plans,
agent sessions, target specimens, or scoring data. The enumeration is exact
conditional on the discrete response codes returned by that calculation.
"""
from collections import defaultdict
from itertools import combinations
from math import comb
from pathlib import Path
import json
import runpy
import sys


def require(ok, label):
    if not ok:
        raise ValueError(label)


def received(word, alphabet):
    """Yield the clean word and each distinct one-symbol corruption once."""
    yield word
    for i, original in enumerate(word):
        for value in range(alphabet):
            if value != original:
                yield word[:i] + (value,) + word[i + 1:]


def prefix_classes(rows, prefix, alphabet):
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        for word in received(tuple(row[j] for j in prefix), alphabet):
            groups[word].append(i)
    return groups


def constraints(rows, groups, available):
    # Prefix distance >= 2 means that in an ambiguous class every surviving
    # model has already used its error. One remaining channel must give
    # DISTINCT outputs for the entire class, even if there are >2 candidates.
    return {word: frozenset(j for j in available
                            if len({rows[i][j] for i in ids}) == len(ids))
            for word, ids in groups.items() if len(ids) > 1}


def menus(available, options):
    demands = set(options.values())
    if frozenset() in demands:
        return []
    for size in range(1, len(available) + 1):
        good = [menu for menu in combinations(available, size)
                if all(not allowed.isdisjoint(menu) for allowed in demands)]
        if good:
            return good
    return []


def verify(rows, prefix, alphabet, options, menu):
    """Construct a controller for this menu and independently simulate faults."""
    require(len(set(prefix + menu)) == len(prefix + menu), "repeated setting")
    policy = {word: next(j for j in menu if j in valid)
              for word, valid in options.items()}
    seen, used = set(), set()
    for row in rows:
        for position in range(-1, len(prefix) + 1):
            for value in range(1 if position == -1 else alphabet):
                observations = []
                for index in range(len(prefix) + 1):
                    if index == len(prefix):
                        setting = policy.get(tuple(observations), menu[0])
                        used.add(setting)
                    else:
                        setting = prefix[index]
                    ideal = row[setting]
                    if index == position and value == ideal:
                        break  # The clean case was already simulated.
                    observations.append(value if index == position else ideal)
                else:
                    transcript = tuple(observations)
                    require(transcript not in seen, "indistinguishable scenarios")
                    seen.add(transcript)
    require(used == set(menu), "redundant menu entry")
    expected = len(rows) * (1 + (len(prefix) + 1) * (alphabet - 1))
    require(len(seen) == expected, "scenario coverage")
    return len(seen)


def enumerate_designs(rows, length=4, alphabet=32):
    channels = tuple(range(len(rows[0])))
    require(0 < length < len(channels) and len(rows) > 1, "shape")
    require(all(len(row) == len(channels) and
                all(type(v) is int and 0 <= v < alphabet for v in row)
                for row in rows), "code range")
    differences = {sum(1 << j for j in channels if x[j] != y[j])
                   for x, y in combinations(rows, 2)}
    too_close = impossible = total = verified = 0
    results = []
    for prefix in combinations(channels, length):
        mask = sum(1 << j for j in prefix)
        # At distance 0 or 1 the first model's clean prefix is also possible
        # under the second. The first can imitate the second on the last scan.
        if any((m & mask) & ((m & mask) - 1) == 0 for m in differences):
            too_close += 1
            continue
        available = tuple(j for j in channels if j not in prefix)
        groups = prefix_classes(rows, prefix, alphabet)
        options = constraints(rows, groups, available)
        best = menus(available, options)
        if not best:
            impossible += 1
            continue
        for menu in best:
            verified += verify(rows, prefix, alphabet, options, menu)
        size = len(best[0])
        total += len(best)
        results.append(dict(prefix=prefix, reachable=len(groups),
                            ambiguous=len(options), minimum_choices=size,
                            index_bits=(size - 1).bit_length(),
                            minimum_menu_count=len(best), menus=best))
    examined = comb(len(channels), length)
    require(too_close + impossible + len(results) == examined, "prefix census")
    return dict(examined=examined, rejected_distance=too_close,
                rejected_no_cover=impossible, feasible=len(results),
                minimum_menus_summed_over_prefixes=total,
                verified_scenarios_across_menus=verified, designs=results)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -ISB menu_check.py /path/to/rockyscience-opensource")
    source = Path(sys.argv[1]).resolve() / "experiments/campaign/manybody/independent.py"
    rows = runpy.run_path(str(source))["spectra"]()
    require(len(rows) == 32 and len(rows[0]) == 25, "PQ05 dimensions")
    print(json.dumps(enumerate_designs(rows), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
