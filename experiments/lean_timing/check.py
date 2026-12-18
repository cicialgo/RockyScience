"""Offline check of the Lean proof and an independent finite calculation."""
import itertools as it
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "Timing.lean"
THEOREMS = (
    "budget", "usesBudget", "sameTrace", "preserve", "sameDecision", "sameRisk",
    "sameCount", "risk_nonincrease", "count_nondec", "Examples.states_all",
    "Examples.states_distinct", "Examples.trapLate", "Examples.trapEarly",
    "Examples.incomparable", "Examples.bothSequential",
)
TABLES = {
    "earlyTable": ("00000 00100 00110 00101 01101 11101", (3, 6, 4, 6)),
    "lateTable": ("00000 10000 01001 00100 10011 01010", (4, 4, 6, 6)),
}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def verify_lean(exe):
    # Use an existing toolchain executable directly. Do not invoke a manager.
    exe = Path(exe).resolve(strict=True)
    require(exe.name in ("lean", "lean.exe"), "expected a direct Lean executable")
    def call(*args):
        p = subprocess.run([str(exe), *args], stdin=subprocess.DEVNULL, cwd=ROOT,
                           capture_output=True, text=True, check=False, timeout=90)
        if p.returncode or p.stderr:
            raise RuntimeError(p.stdout + p.stderr)
        return p.stdout.strip()
    version = call("--version")
    require(version.startswith("Lean (version 4.32.0,"), "use Lean 4.32.0")
    text = SOURCE.read_text(encoding="utf-8")
    require(text.startswith("import Init\n") and not re.search(
        r"\b(sorry|axiom|admit|native_decide|unsafe|implemented_by|extern)\b", text), "source policy")
    lines = call("-j1", "Timing.lean").splitlines()
    expected = [f"'Feedback.{n}' does not depend on any axioms" for n in THEOREMS]
    require(lines == expected, "unexpected proof audit\n" + "\n".join(lines))
    print("Lean 4.32.0", len(lines), "checked declarations with no axiom dependencies")
    return text

def score(rows, actions):
    # Tally distinct complete action and reading traces.
    counts = Counter()
    for row in rows:
        path = actions(row)
        require(len(path) == len(set(path)) == 3, "invalid setting sequence")
        counts[tuple((a, row[a]) for a in path)] += 1
    return sum(n == 1 for n in counts.values())

def enumerate_plans(rows):
    # Every branch is assigned, including branches that no state can reach.
    actions = range(5)
    fixed = early = late = seq = 0
    totals = [0] * 4
    for triple in it.permutations(actions, 3):
        fixed = max(fixed, score(rows, lambda r: triple))
        totals[0] += 1
    for a in actions:
        rest = [x for x in actions if x != a]
        for pairs in it.product(it.permutations(rest, 2), repeat=2):
            early = max(early, score(rows, lambda r: (a,) + pairs[r[a]]))
            totals[1] += 1
        for b in rest:
            for last in it.product([x for x in rest if x != b], repeat=4):
                late = max(late, score(rows, lambda r: (a, b, last[2*r[a] + r[b]])))
                totals[2] += 1
        for second in it.product(rest, repeat=2):
            choices = [[x for x in rest if x != second[h//2]] for h in range(4)]
            for last in it.product(*choices):
                def route(r):
                    b = second[r[a]]
                    return a, b, last[2*r[a] + r[b]]
                seq = max(seq, score(rows, route))
                totals[3] += 1
    require(totals == [60, 720, 1620, 6480], "missing plans")
    return fixed, early, late, seq

def main():
    if len(sys.argv) != 2:
        raise SystemExit("python3 -ISB check.py /path/to/lean-4.32.0/bin/lean")
    text = verify_lean(sys.argv[1])
    for name, (expected_rows, expected_scores) in TABLES.items():
        body = text.split("def " + name + " :", 1)[1].split("\n\n", 1)[0]
        data = [line.split(" => row ")[1].split() for line in body.splitlines()[1:]]
        require(all(v in ("true", "false") for r in data for v in r), "binary input")
        rows = [[int(v == "true") for v in row] for row in data]
        require(rows == [list(map(int, row)) for row in expected_rows.split()], "table changed")
        values = enumerate_plans(rows)
        require(values == expected_scores, "optimum mismatch")
        print(name, *values)

if __name__ == "__main__":
    main()

