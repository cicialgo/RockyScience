"""Independent check of winning strategy and refutations using plain ternary strings."""
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path


def check(certificate):
    rows = json.loads((Path(__file__).resolve().parent.parent /
                       "transfer/certificate.json").read_bytes())["codewords"]
    words = [r["digits"] for r in rows]
    assert len(set(words)) == len(words) == 28
    stats = {}

    def replay(plan, timetable):
        # The wrong reply is a literal replacement digit, independent of its truth.
        # Cache neither choices nor transitions from the solver.
        signatures = {}
        reached = set()
        for i, row in enumerate(words):
            for k, replacement in [(-1, "")] + list(product(range(6), "012")):
                prefix = ""
                used = set()
                for step in timetable:
                    reached.add(prefix)
                    panel = plan[prefix]
                    assert len(panel) == step and len(set(panel)) == step
                    assert all(0 <= j < 16 and j not in used for j in panel)
                    used.update(panel)
                    for j in panel:
                        prefix += replacement if k == len(prefix) else row[j]
                assert len(used) == 6
                assert signatures.setdefault(prefix, i) == i
        assert set(plan) == reached
        assert len(signatures) == 364
        assert Counter(signatures.values()) == {i: 13 for i in range(28)}
        return len(signatures)

    def reject(witness, panel, available, depth, candidates):
        # Each rejected decision must include a legal adversarial reply.
        # Histories are lists of surviving row IDs and prefix Hamming distances.
        counter["rejected_choices"] += 1
        answer, children = witness
        assert len(answer) == len(panel) and set(answer) <= set("012")
        next_states = []
        for i, errors in candidates:
            new_errors = errors + sum(words[i][j] != d for j, d in zip(panel, answer))
            if new_errors <= 1:
                next_states.append((i, new_errors))
        assert next_states
        left = sum(schedule[depth + 1:])
        weight = sum(1 + 2 * left * (errors == 0) for _, errors in next_states)
        if children is None:
            # For a fixed row with an error still available, the no-error suffix
            # and each of the 2*left one-error suffixes all differ.
            assert weight > 3 ** left
            counter["capacity_obstructions"] += 1
            return
        assert left > 0
        unused = tuple(j for j in available if j not in panel)
        opts = list(combinations(unused, schedule[depth + 1]))
        assert len(opts) == len(children)
        for option, sub in zip(opts, children):
            reject(sub, option, unused, depth + 1, next_states)

    assert set(certificate) == set(range(5))
    for m, entry in certificate.items():
        schedule = (1,) * m + (2,) + (1,) * (4 - m)
        counter = Counter()
        all_panels = set(combinations(range(16), schedule[0]))
        assert not set(entry["win"]) & set(entry["lose"])
        assert set(entry["win"]) | set(entry["lose"]) == all_panels
        for panel, plan in entry["win"].items():
            assert tuple(plan[""]) == panel
            counter["replayed_leaves"] += replay(plan, schedule)
        for panel, proof in entry["lose"].items():
            reject(proof, panel, tuple(range(16)), 0, [(i, 0) for i in range(28)])
        stats[m] = dict(counter)
    # Derive the sequential strategy by delaying the first reply for one more scan.
    for panel, plan in certificate[0]["win"].items():
        sequential = dict(plan)
        sequential[""] = panel[:1]
        for digit in "012":
            sequential[digit] = panel[1:]
        stats[0]["sequential_leaves"] = replay(sequential, (1,) * 6)
    return stats
