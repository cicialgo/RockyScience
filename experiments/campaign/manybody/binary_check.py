"""Independent PQ05 census of two-entry suffix menus.

Run python3 -ISB binary_check.py /path/to/rockyscience-opensource

The only computational input is the public real-space spectral calculation.
After completing the enumeration, compare all rows with commands.csv if
available. Neither timing.py nor commands.py is imported. A menu is an
unordered pair of distinct suffix sets. Different mappings from observations
to a given pair do not create new menus. The control bit is reliable. The
decoder keeps the measurements. At most one detector code may be replaced.
"""
import csv
from functools import lru_cache
from itertools import combinations
import json
from math import comb, floor, log1p
from pathlib import Path
import runpy
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def real_codes(folder):
    solve = runpy.run_path(str(folder / "census.py"))["independent"]
    rows = []
    for model in range(32):
        values = [8 * log1p(12 * x) for x in solve(model)]
        require(len(values) == 25 and all(
            x >= 0 and abs(x - round(x)) > 0.0003 for x in values
        ), "spectrum or quantizer margin")
        rows.append(tuple(min(31, floor(x)) for x in values))
    return rows


def observations(rows, opening, alphabet):
    """All prefixes at distance zero or one from a noiseless reading."""
    groups = {}
    for model, sequence in enumerate(rows):
        clean = tuple(sequence[q] for q in opening)
        groups.setdefault(clean, []).append((model, 0))
        for j, true in enumerate(clean):
            for z in range(alphabet):
                if true != z:
                    word = clean[:j] + (z,) + clean[j + 1:]
                    groups.setdefault(word, []).append((model, 1))
    return [v for v in groups.values() if len(v) > 1]


def binary_choices(options, available):
    """For each first entry intersect the responses that still need coverage."""
    demands = sorted(set(options), key=lambda x: bin(x).count("1"))
    single = available
    for mask in demands:
        single &= mask
    count = 0
    while available:
        first = available & -available
        available ^= first
        second = available  # Strict order avoids double counting.
        for mask in demands:
            if not mask & first:
                second &= mask
                if not second:
                    break
        count += bin(second).count("1")
    return bin(single).count("1"), count


def census(rows, k, scans=5, alphabet=32):
    channels = tuple(range(len(rows[0])))
    d = scans - k
    require(0 < k < scans <= len(channels), "invalid scan count")
    suffixes = list(combinations(channels, d))
    all_suffixes = (1 << len(suffixes)) - 1
    contains = [0] * len(channels)
    for index, suffix in enumerate(suffixes):
        for j in suffix:
            contains[j] |= 1 << index

    agreements = {(i, j): tuple(q for q in channels if rows[i][q] == rows[j][q])
                  for i, j in combinations(range(len(rows)), 2)}
    agreement_sets = set(agreements.values())

    @lru_cache(maxsize=None)
    def distinguish(equal, distance):
        # A suffix fails a distance requirement if it contains any subset
        # of d - distance + 1 coordinates on which the two models agree.
        if distance > d:
            return 0
        bad = 0
        for subset in combinations(equal, d - distance + 1):
            members = all_suffixes
            for j in subset:
                members &= contains[j]
            bad |= members
        return all_suffixes ^ bad

    # A pair at prefix distance 0 or 1 can have the same received prefix
    # with that many errors in total. Its suffix needs the remaining distance
    # to 3. This necessary condition rejects most longer openings at once.
    minimum = max(0, 3 - d)
    barred = set()
    if minimum:
        for equal in agreement_sets:
            barred.update(combinations(equal, k - minimum + 1))

    results = {}
    examined = skipped = rejected = 0
    for opening in combinations(channels, k):
        examined += 1
        if barred and any(subset in barred for subset in
                          combinations(opening, k - minimum + 1)):
            skipped += 1
            continue
        unused = all_suffixes
        for j in opening:
            unused &= ~contains[j]
        classes = observations(rows, opening, alphabet)
        options = []
        for hypotheses in classes:
            possible = unused
            for (i, a), (j, b) in combinations(hypotheses, 2):
                # Disjoint suffix balls of radii 1-a and 1-b.
                possible &= distinguish(agreements[i, j], 3 - a - b)
                if not possible:
                    break
            if not possible:
                rejected += 1
                break
            options.append(possible)
        else:
            one, two = binary_choices(options, unused)
            results[opening] = dict(ambiguous=len(classes), single_entry_tables=one,
                                    two_entry_tables=two)
    require(examined == comb(len(channels), k) == skipped + rejected + len(results),
            "incomplete enumeration")
    summary = dict(first=k, examined=examined, excluded_by_distance=skipped,
                   excluded_by_reply=rejected, feasible=len(results),
                   single_entry=sum(x["single_entry_tables"] > 0 for x in results.values()),
                   binary=sum(x["two_entry_tables"] > 0 for x in results.values()),
                   two_entry_tables=sum(x["two_entry_tables"] for x in results.values()))
    return summary, results


def crosscheck(path, results):
    expected = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            opening = tuple(map(int, row["opening"].split()))
            require(len(opening) == int(row["first"]) and opening not in expected,
                    "inconsistent opening")
            two = int(row["two_entry_tables"])
            require((int(row["entries"]) == 2) == (two > 0), "minimum menu size")
            expected[opening] = dict(ambiguous=int(row["ambiguous"]),
                                     single_entry_tables=0, two_entry_tables=two)
    require(results == expected, "independent census differs from commands.csv")
    return len(expected)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -ISB binary_check.py /path/to/rockyscience-opensource")
    folder = Path(sys.argv[1]).resolve() / "experiments/campaign/manybody"
    rows = real_codes(folder)
    summaries, all_results = [], {}
    for k in range(1, 5):
        summary, designs = census(rows, k)
        summaries.append(summary)
        all_results.update(designs)
    require(not any(s["single_entry"] for s in summaries), "a fixed five-scan panel exists")
    comparison = folder / "commands.csv"
    checked = crosscheck(comparison, all_results) if comparison.is_file() else None
    print(json.dumps(dict(summary=summaries, checked_csv_rows=checked,
                          openings=[dict(opening=k, **v) for k, v in all_results.items()]),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
