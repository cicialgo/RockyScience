"""Check the Lean proof and exhaust the three one-error distance thresholds."""
from itertools import product
from pathlib import Path
import re
import subprocess
import sys

THEOREMS = (
    "local_triangle triangle same_readings overwrite build_common overlap remaining "
    "tail_fresh captured select_unique necessary sufficient block_iff policy_iff "
    "one_error fixed_panel"
).split()


def verify(lean):
    path = Path(__file__).resolve().with_name("Channel.lean")
    source = path.read_text()
    version = subprocess.check_output([lean, "--version"], text=True)
    if not version.startswith("Lean (version 4.32.0,"):
        raise RuntimeError("Use the installed Lean 4.32.0 executable.")
    if re.findall(r"^import (.+)$", source, re.M) != ["Init"]:
        raise ValueError("Unexpected import.")
    if re.findall(r"^theorem (\w+)", source, re.M) != THEOREMS:
        raise ValueError("Unexpected theorem list.")
    reports = re.findall(r"^#print axioms Channel\.(\w+)$", source, re.M)
    if reports != THEOREMS:
        raise ValueError("Missing a dependency report.")
    output = subprocess.check_output([lean, "-j1", str(path)], text=True,
                                     stderr=subprocess.STDOUT, timeout=60)
    expected = [f"'Channel.{name}' does not depend on any axioms" for name in THEOREMS]
    if output.strip().splitlines() != expected:
        raise AssertionError(output)
    print(f"Lean 4.32.0 verified {len(THEOREMS)} channel theorems with no axiom dependencies")


def exhaustive():
    """Independent finite cross-check, using actual outcome sets for each model."""
    tested = 0
    for alphabet in (2, 3):
        for n in range(5):
            words = list(product(range(alphabet), repeat=n))

            def distance(x, y):
                return sum(a != b for a, b in zip(x, y))

            # The model may have spent its substitution before this batch.
            balls = {(x, r): {z for z in words if distance(x, z) <= r}
                     for x in words for r in (0, 1)}
            for x, y in product(words, repeat=2):
                for r, s in product((0, 1), repeat=2):
                    distinguish = balls[x, r].isdisjoint(balls[y, s])
                    if distinguish != (distance(x, y) > r + s):
                        raise AssertionError((x, y, r, s))
                    tested += 1
    if tested != 4 * sum((2**n)**2 + (3**n)**2 for n in range(5)):
        raise AssertionError("Incomplete finite enumeration.")
    print(f"Checked {tested:,} ordered pairs with residual budgets in {{0,1}}")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("Usage: python3 -ISB check.py [path-to-Lean-4.32.0]")
    default = Path.home()/".elan/toolchains/leanprover--lean4---v4.32.0/bin/lean"
    verify(sys.argv[1] if len(sys.argv) == 2 else str(default))
    exhaustive()
