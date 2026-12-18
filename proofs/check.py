"""Recompile the pinned joint citation stopping proof under the restricted Lean runtime."""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from rockyscience.packs.math_lean import lean_core as lean

PIN = "f95cdb4bcc877dccdb678375a5a0171ee15cbbb7684cc0aad907b25aaa3aaf8e"


def main():
    source = lean.pinned(HERE / "EarlyStop.lean", PIN).decode()
    targets = {n: line.split()[-1] for n, line in enumerate(source.splitlines(), 1)
               if line.startswith("#print axioms ")}
    lean.require(len(targets) == len(set(targets.values())) == 17)
    code, raw = lean._run(source)
    lean.require(code == 0, "Lean did not finish.")
    checked = {}
    for line in raw.decode().splitlines():
        row = json.loads(line, object_pairs_hook=lean.strict_object)
        lean.require(row['fileName'] == '<stdin>' and row['severity'] == 'information')
        name = targets[row['pos']['line']]
        msg = row['data'].strip()
        m = re.fullmatch(re.escape("'" + name + "' ") +
                         r"(?:does not depend on any axioms|depends on axioms: \[([^\]]+)\])", msg)
        lean.require(name not in checked and m is not None, "Incomplete axiom audit")
        axioms = sorted(a.strip() for a in m[1].split(",")) if m[1] else []
        lean.require(set(axioms) <= {"propext", "Classical.choice", "Quot.sound"})
        checked[name] = axioms
    lean.require(set(checked) == set(targets.values()))
    print(json.dumps(dict(proof_sha256=PIN, declarations=checked), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
