"""Independent full-distribution audit. Run with Python 3.10+ and no third-party packages."""
import csv
from fractions import Fraction
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import calculate as primary

# Bit i denotes report i. Here a network is a partition into masks of affected
# reports. State truth is encoded by the eight reports before any errors.
GROUPS = {
    "N0": (7, 8, 16, 32, 64, 128),
    "N1": (1, 2, 4, 8, 112, 128),
    "N2": (23, 232),
    "I": (1, 2, 4, 8, 16, 32, 64, 128),
}
STATES = ((0, 19), (240, 22), (15, 24), (255, 35))
# Each column below is the cost across states for a single decision.
COST = ((0, 3, 2, 6), (5, 0, 7, 3), (6, 9, 0, 4), (12, 7, 6, 0))
ACCURACY = (98, 95, 90, 84, 97, 93, 91, 83)
MASKS = [[m for m in range(256) if m.bit_count() == k] for k in range(5)]


def require(ok, where):
    if not ok:
        raise ValueError(f"Disagreement at {where!r}")


def subsets(mask):
    sub = mask
    while True:
        yield sub
        if sub == 0:
            break
        sub = (sub - 1) & mask


def ids(mask):
    return tuple(i for i in range(8) if mask & (1 << i))


def full_model(groups):
    """Enumerate every shared reversal vector and every local error pattern."""
    normalizer = 100 * 5**len(groups) * 100**8
    flips = [1]
    for correct in ACCURACY:
        flips = [w * correct for w in flips] + [w * (100 - correct) for w in flips]
    joint = [[0] * 256 for _ in STATES]
    for reverse in range(1 << len(groups)):
        multiplier = 4**(len(groups) - reverse.bit_count())
        shift = sum(groups[i] for i in ids(reverse))
        for s, (truth, prior) in enumerate(STATES):
            center = truth ^ shift
            for error, weight in enumerate(flips):
                joint[s][center ^ error] += prior * multiplier * weight
    for row, (_, prior) in zip(joint, STATES):
        require(min(row) > 0 and sum(row) * 100 == prior * normalizer, "normalization")
    return joint, normalizer


def schedule(count, cuts):
    """Cuts use three bits to mark reveal times after reads 1, 2 and 3."""
    ends = [i + 1 for i in ids(cuts)] + [4]
    return tuple(b - a for a, b in zip([count] + ends, ends)) if count < 4 else ()


def verify_network(name, groups):
    model, scale = full_model(groups)
    partition = primary.PARTITIONS[name]
    primary_costs = primary.optimize(partition)
    best, openings = {}, {}
    histories = nodes = choices = 0
    for k in range(4, -1, -1):
        for known in MASKS[k]:
            # Marginalize all 256 possible outputs onto this observed subset.
            events = {value: [0] * 4 for value in subsets(known)}
            for pattern in range(256):
                event = events[pattern & known]
                for state in range(4):
                    event[state] += model[state][pattern]
            require(sum(sum(row) for row in events.values()) == scale, (name, known))
            for bits, masses in events.items():
                history = tuple((i, (bits >> i) & 1) for i in ids(known))
                origin = primary.joint(history, partition)
                require(len(origin) == 4 and all(w * primary.SCALE == v * scale
                        for w, v in zip(masses, origin)), (name, history))
                histories += 1
                for cuts in range(0, 8, 1 << k):
                    if k == 4:
                        costs = {d: sum(masses[j] * COST[d][j] for j in range(4))
                                 for d in range(4)}
                    else:
                        next_size = (cuts & -cuts).bit_length() if cuts else 4
                        rest = cuts & (cuts - 1)
                        costs = {}
                        for after in MASKS[next_size]:
                            if after & known != known:
                                continue
                            added = known ^ after
                            costs[ids(added)] = sum(best[after, bits | read, rest]
                                                    for read in subsets(added))
                    key = history, schedule(k, cuts)
                    current = primary_costs[key]
                    require(costs.keys() == current.keys() and
                            all(c * primary.SCALE == current[a] * scale
                                for a, c in costs.items()), (name, key))
                    v = best[known, bits, cuts] = min(costs.values())
                    if not k:
                        openings[cuts] = sorted(list(a) for a, c in costs.items() if c == v)
                    choices += len(costs)
                    nodes += 1
    require(histories == 1697 and nodes == len(primary_costs) == 1864, "coverage")
    risks = {m: Fraction(best[0, 0, m], scale) for m in range(8)}
    for more in range(8):
        for fewer in subsets(more):
            require(risks[more] <= risks[fewer], (name, "refinement", fewer, more))
    print(name, histories, "histories,", nodes, "nodes,", choices, "costs verified")
    return risks, openings


def main():
    raw = (ROOT / "results.csv").read_bytes()
    require(primary.render().encode("ascii") == raw, "deterministic CSV")
    with (ROOT / "results.csv").open(encoding="ascii", newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == 32, "row count")
    for name, groups in GROUPS.items():
        risks, openings = verify_network(name, groups)
        for cuts, value in risks.items():
            label = "+".join(map(str, schedule(0, cuts)))
            matches = [row for row in rows if row["network"] == name and row["schedule"] == label]
            require(len(matches) == 1, (name, label))
            row = matches[0]
            rank = 1 + len({risk for risk in risks.values() if risk < value})
            require(int(row["rank"]) == rank and json.loads(row["first_batch_sets"]) == openings[cuts],
                    (name, label, "ties or ranking"))
            for form in ("fraction", "decimal"):
                require(Fraction(row["risk_" + form]) == value and
                        Fraction(row["gain_from_4_" + form]) == risks[0] - value,
                        (name, label, form))
    print("Verified all 32 rows, exact ties, ranks, gains and refinements.")


if __name__ == "__main__":
    main()
