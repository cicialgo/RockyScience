"""Verify dependency reports and cross-check the circuit with finite minimax search."""
from functools import lru_cache
from itertools import product
from pathlib import Path
import re
import subprocess
import sys


def verify(lean):
    source = Path(__file__).resolve().with_name("Robust.lean")
    version = subprocess.check_output([lean, "--version"], text=True)
    if not version.startswith("Lean (version 4.32.0,"):
        raise RuntimeError("Use Lean 4.32.0")
    declarations = re.findall(r"^#print axioms (\S+)$", source.read_text(), re.M)
    if len(set(declarations)) != 21 or len(declarations) != 21:
        raise AssertionError("Expected 21 distinct dependency reports")
    output = subprocess.check_output([lean, "-j1", str(source)], text=True)
    expected = ["'%s' does not depend on any axioms" % d for d in declarations]
    if output.strip().splitlines() != expected:
        raise AssertionError(output)
    print("Lean 4.32.0 verified 21 declarations with no axiom dependencies")


def radii(currents, budgets):
    states = tuple(product(range(3,9), repeat=2))
    actions = tuple(product((0,1), currents))

    @lru_cache(None)
    def best(remaining, k):
        if k == 0:
            totals = list(map(sum, remaining))
            return (max(totals) - min(totals) + 1) // 2
        scores = []
        for site,current in actions:
            groups = {}
            for device in remaining:
                codes = {(current * device[site] + noise) // 4 for noise in (-1,0,1)}
                for code in codes:
                    groups.setdefault(code, []).append(device)
            scores.append(max(best(tuple(group), k-1) for group in groups.values()))
        return min(scores)

    return [best(states,k) for k in budgets]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the local Lean 4.32.0 executable as the only argument")
    verify(sys.argv[1])
    weak = radii((1,), range(5))
    rich = radii((1,6), range(3))
    if weak != [5,5,5,5,5] or rich != [5,3,0]:
        raise AssertionError((weak,rich))
    print("Unit current, budgets 0..4", weak)
    print("Either current, budgets 0..2", rich)
