"""Replay the porous-ring bound and finite grid offline, optionally checking Lean."""
import argparse
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys


def check_digest(path, digest):
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Digest mismatch for {path.name}")


def run(script, *args):
    result = subprocess.run(
        [sys.executable, "-ISB", script.name, *args], cwd=script.parent,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, timeout=480, check=True,
    )
    return json.loads(result.stdout)


def compare(value, reference, field="panel"):
    """Allow rounding differences only for continuous numerical outputs."""
    if type(value) is type(reference):
        if isinstance(reference, dict) and value.keys() == reference.keys():
            for key, expected in reference.items():
                compare(value[key], expected, f"{field}.{key}")
            return
        if isinstance(reference, float):
            if math.isclose(value, reference, rel_tol=1e-9, abs_tol=1e-11):
                return
        elif value == reference:
            return
    raise ValueError(f"{field} differs from expected.json")


def verify(root, lean=None):
    flow = root / "flow"
    theorem = root / "theorem"
    manifest = flow / "release.sha256"
    check_digest(manifest, "3e4e85cbd6cff12c33ad3a1be1505c81a11ab09cf9c61f891f8499c29cb321e2")
    for line in manifest.read_text().splitlines():
        digest, name = line.split("  ")
        check_digest(flow / name, digest)
    check_digest(theorem / "check.py", "27630175e054dfb56a1a3f42babc3240bfc3627422e5f4ae5061a9d5918c3da6")
    check_digest(theorem / "Midpoint.lean", "d101a2a230914a85f9ac9cbbea955bfab65905d3ee39b6231f9b7114cceada9a")

    bounds = run(flow / "bound.py")
    if bounds != json.loads((flow / "inequalities.json").read_bytes()):
        raise ValueError("Rational inequalities changed")
    lower = Fraction(bounds[0]["min_max_pure_quadratic"])
    if Fraction(bounds[0]["tolerance"]) != Fraction("0.00015") or lower <= Fraction("0.0008129"):
        raise ValueError("Pure quadratic coefficient bound failed")
    panel = run(flow / "reproduce.py")
    compare(panel, json.loads((flow / "expected.json").read_bytes()))
    counts = [panel["orders"][str(d)]["tracking"] for d in range(4)]
    if panel["analytic_lower_bound"] != float(lower) or counts != [0, 0, 64, 64]:
        raise ValueError("Mismatch between the analytical bound and the grid report")
    print(f"At y=0 the coefficient bound is {lower}. On the full (x,y) grid, "
          f"{panel['tests']:,} evaluations gave {counts} passes out of 64 media for degrees 0 to 3.")

    if lean is None:
        print("Lean proof skipped. Pass --lean /absolute/path/to/lean for Lean 4.32.0.")
        return
    proof = run(theorem / "check.py", str(lean))
    if len(proof["verified"]) != 5 or len(proof["negative_controls"]) != 2:
        raise ValueError("Incomplete Lean checks")
    print("Lean checked the algebraic reduction under the stated assumptions. "
          "Five axiom reports matched and both modified proofs failed as expected.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, help="absolute path to local Lean 4.32.0")
    args = parser.parse_args()
    if args.lean and not (args.lean.is_absolute() and args.lean.is_file()):
        parser.error("Expected an absolute path to an existing Lean executable.")
    verify(Path(__file__).resolve().parent, args.lean)
