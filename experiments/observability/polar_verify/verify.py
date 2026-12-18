"""Check the finite ingredients of the three-qubit covering lemma, without cover search."""
from itertools import combinations
import json

POINTS = tuple(range(1, 64))


def commuting(p, q):
    # Two local, nonidentity, unequal Pauli factors anticommute.
    count = 0
    for j in range(3):
        a = ((p >> j) & 1) + 2 * ((p >> (3 + j)) & 1)
        b = ((q >> j) & 1) + 2 * ((q >> (3 + j)) & 1)
        count += int(a != 0 and b != 0 and a != b)
    return count % 2 == 0


def frames():
    catalog = {}
    for a, b, c in combinations(POINTS, 3):
        if not (commuting(a, b) and commuting(a, c) and commuting(b, c)):
            continue
        if a ^ b ^ c == 0:
            continue
        support = frozenset((a, b, c, a ^ b, a ^ c, b ^ c, a ^ b ^ c))
        catalog.setdefault(support, (a, b, c))
    return catalog


def cliques(neighbors, partial=(), choices=POINTS):
    if len(partial) == 7:
        yield frozenset(partial)
        return
    for k, p in enumerate(choices):
        if len(choices) - k < 7 - len(partial):
            break
        tail = tuple(q for q in choices[k+1:] if q in neighbors[p])
        yield from cliques(neighbors, partial + (p,), tail)


def check():
    catalog = frames()
    assert len(catalog) == 135
    perp = {p: frozenset(q for q in POINTS if commuting(p, q)) for p in POINTS}
    assert len(set(perp.values())) == 63
    assert all(len(h) == 31 for h in perp.values())
    assert set(cliques(perp)) == set(catalog)
    counts = {3: 0, 7: 0}
    for p, h in perp.items():
        for frame in catalog:
            size = len(h & frame)
            assert size == (7 if p in frame else 3)
            counts[size] += 1
    assert counts == {3: 7560, 7: 945}
    # For any covering list of ten frames, compare both incidence counts.
    excess = 10 * 7 - 63
    admissible = []
    for multiplicity in range(1, 11):
        inside = 7 * multiplicity + 3 * (10 - multiplicity) - 31
        if 0 <= inside <= excess:
            admissible.append([multiplicity, inside])
    assert excess == 7 and admissible == [[1, 3], [2, 7]]
    return dict(nonzero_points=len(POINTS), frames=len(catalog),
                hyperplane_nonzero_points=31, intersections_of_size_3=counts[3],
                intersections_of_size_7=counts[7], total_excess=excess,
                allowed_multiplicity_and_hyperplane_excess=admissible,
                commuting_seven_sets=len(catalog))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Please enable assertions.")
    print(json.dumps(check(), indent=2))
