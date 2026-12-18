"""Minimum command table for a reader retaining the full XXZ response."""
import csv
from functools import lru_cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from timing import codes, require, cells, possible, suffix_masks, enumerate_prefixes, audit_success

weight = getattr(int, "bit_count", lambda v: bin(v).count("1"))


def indices(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def minimum(constraints):
    """Count unordered minimum hitting sets. Each mask lists usable suffixes.

    Pivot on the shortest clause. Partition tables by their first member of
    this clause, deleting all earlier members from every remaining clause.
    Stop at the first feasible size, so no table has redundant entries.
    """
    def reduce(rows):
        keep = []
        for row in sorted(set(rows), key=lambda x: (weight(x), x)):
            if not any(k & row == k for k in keep):
                keep.append(row)
        return tuple(keep)

    @lru_cache(maxsize=4096)
    def solve(rows, size):
        if not rows:
            return 1, ()
        if not size or not rows[0]:
            return 0, ()
        common = rows[0]
        for v in rows[1:]:
            common &= v
            if not common:
                break
        if common:
            return weight(common), (next(indices(common)),)
        if size == 1:
            return 0, ()
        total, sample, excluded = 0, (), 0
        for idx in indices(rows[0]):
            bit = 1 << idx
            excluded |= bit
            remaining = (v & ~excluded for v in rows[1:] if not v & bit)
            n, rest = solve(reduce(remaining), size - 1)
            if n and not total:
                sample = tuple(sorted((idx, *rest)))
            total += n
        return total, sample

    rows = reduce(constraints)
    require(rows and rows[0], "empty obligation or no permissible suffix")
    for size in range(1, len(rows)+1):
        total, sample = solve(rows, size)
        if total:
            require(len(sample) == size and all(any(r & (1 << i) for i in sample) for r in rows),
                    "witness table")
            return size, total, sample
    raise ValueError("No covering table.")


def analyze(G, k):
    plans = enumerate_prefixes(G, k)
    suffixes, containing, masks = suffix_masks(G, 5-k)
    for opening in plans:
        available = (1 << len(suffixes))-1
        for q in opening:
            available &= ~containing[q]
        needs = {y: possible(a, b, available, masks) for y, a, b in cells(G, opening, 5-k)}
        width, count, table = minimum(needs.values())
        require(width >= 2, "would contradict the fixed scan lower bound")
        selected = tuple(suffixes[i] for i in table)
        require(all(not set(opening) & set(z) for z in selected), "overlap")
        # Even on singleton histories, choose the first entry and finish all five.
        policy = {}
        for model in range(32):
            ideal = tuple(G[q][model] for q in opening)
            for pos in range(k):
                for code in range(32):
                    y = ideal[:pos] + (code,) + ideal[pos+1:]
                    chosen = next(i for i in table if (1 << i) & needs.get(y, available))
                    policy[y] = suffixes[chosen]
        audit_success(G, opening, policy)
        yield dict(first=k, opening=' '.join(map(str, opening)), ambiguous=len(needs),
                   entries=width, bits=(width-1).bit_length(), minimum_tables=count,
                   two_entry_tables=count if width == 2 else 0,
                   witness=' | '.join(' '.join(map(str, z)) for z in selected))


def study():
    G = codes()
    rows = []
    for k in range(1, 5):
        group = list(analyze(G, k))
        require(len(group) == (2,40,46,3)[k-1], "opening count")
        rows.extend(group)
        for size in sorted(set(r["entries"] for r in group)):
            subset = [r for r in group if r["entries"] == size]
            print(f"{k}+{5-k}  {len(subset):2d} openings   {size} entries   "
                  f"{sum(r['minimum_tables'] for r in subset)} minimum tables", flush=True)
    return rows


def main():
    rows = study()
    path = HERE / "commands.csv"
    if sys.argv[1:] == ["--csv"]:
        with path.open("x", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    elif sys.argv[1:]:
        raise SystemExit("Run without arguments to verify the supplied commands.csv.")
    with path.open(encoding="utf8") as f:
        require(list(csv.DictReader(f)) == [{k:str(v) for k,v in r.items()} for r in rows],
                "published command tables")
    print("Checked", len(rows), "witnesses against", len(rows)*4992, "transcripts.")


if __name__ == "__main__":
    main()
