# Resource provenance and reuse

The [terminal workbench](README.md) supports local experiments, inspection of public task inputs and replay of reported counts. These uses require different data. The table identifies what a reader can check from this source tree.

| Material | Origin and scope | What to check |
|---|---|---|
| [Table 2 benchmarks](benchmarks/README.md) | Aggregate counts, paired statistics, and 80 public task specifications for **RockyBench-80** (20 tasks per discipline; 640 sessions). | Run [`benchmarks/reproduce.py`](benchmarks/reproduce.py) offline and verify [`benchmarks/rockybench80_public/public.sha256`](benchmarks/rockybench80_public/public.sha256). Held-out grading keys are archived separately to preserve blind evaluation. |
| [Interactive labs](LABS.md) | Project-authored teaching cases and simulated observations. | Inspect the model, units and assumptions for each case. A successful check applies to that model and input. |
| [Web evidence study](WEB-SOURCES.md) | Offline retrieval and early-stopping study across 810 paired displays. | See the linked source record for attribution and scoring conditions. [Replay the counts](experiments/web/README.md) using the stated denominators. |

## Benchmark scope and held-out separation

The [lab sessions](rockyscience/labs.py) and [demo pairs](rockyscience/cli.py) expose synthetic inputs and checks for interactive experimentation and teaching. In the local demo code, `held_out` runs the stronger local check with visible parameters, whereas benchmark held-out grading keys and test instances are archived separately to prevent test-set leakage.

The [example library trial](examples/reader_case.json) and [transit reader](rockyscience/example/catalog.json) are synthetic examples, and the NBER-style IDs in [the ranking example](examples/04_evidence_voi_and_stop.py) are synthetic labels. The [Web evidence study](WEB-SOURCES.md) documents the 12 public NBER working papers used in the offline retrieval and early-stopping study.

For controlled benchmark evaluations, expose only the assigned task view and permitted tools to each solver (`include_user=False`).

## Lean signature index

[theorems.json](rockyscience/packs/math_lean/theorems.json) contains 372 distinct declaration names and their displayed signatures from [Lean 4.32.0, Init](https://github.com/leanprover/lean4/tree/8c9756b28d64dab099da31a4c09229a9e6a2ef35). The fixed selection comes from the RockyBench-80 mathematics search index. Its original `items` mapping was sorted by name and rendered as a UTF-8 JSON array of `name` and `signature` records with two-space indentation and a final newline. The public array preserves every name and signature in that mapping. It covers ten namespaces and includes declarations such as `And.casesOn`. Search covers only these entries.

The index ships no Lean implementation files, proof bodies, compiler binaries or compiled modules. The [Init manifest](rockyscience/packs/math_lean/init.sha256) records hashes for 3,009 locally installed artifacts. [The verifier](rockyscience/packs/math_lean/lean_core.py) pins the manifest and the ARM macOS executable. [The adapter](rockyscience/packs/math_lean/instrument.py) pins the JSON and seven separate statement templates. Search works offline. [Checking a submitted proof](LEAN.md) requires the matching toolchain and sandbox.

### Recheck all displayed types

From the source root, use the already installed, pinned Lean distribution. The following read-only check takes the released names as its selection, asks Lean to print each type using only `import Init`, and compares the complete output including line breaks. It also checks the executable and all manifest entries. It does not run an installer or invoke a toolchain manager.

```sh
python3 -ISB - "$HOME/.elan/toolchains/leanprover--lean4---v4.32.0" <<'PY'
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1]).resolve()
pack = Path("rockyscience/packs/math_lean")
def checked(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise SystemExit(f"Digest mismatch for {path}")
    return data

lean = root / "bin/lean"
checked(lean, "1b370cfcbf44e80d1b004ab1b1ab9a4c73951f9f7c242140bcff9bc577576554")
manifest = checked(pack / "init.sha256", "3f8a8ab9c6dadf775bd3f52d7c8dc0effeabf8d18c6f0c6f076851edc50a61c9")
for line in manifest.decode().splitlines():
    digest, name = line.split("  ", 1)
    checked(root / "lib/lean" / name, digest)
rows = json.loads(checked(pack / "theorems.json", "7c70adeba660310e72d1ea15a4c6b348aee3b38e063ef10d7ac7f6fd01a52b95"))
source = "import Init\n" + "".join("#check " + row["name"] + "\n" for row in rows)
expected = "".join(row["signature"] + "\n" for row in rows).encode()
actual = subprocess.run([lean, "-j1", "--stdin"], cwd=root, input=source.encode(),
                        env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                        stdout=subprocess.PIPE, check=True, timeout=60).stdout
if actual != expected:
    raise SystemExit("Lean signature output differs")
print(len(rows), "signatures matched")
PY
```

## Attribution and maintenance

The project code carries the [MIT license](LICENSE). External tools, publications and models retain their own terms. Preserve the copyright and license notices for the components you reuse.

- The [reader](rockyscience/reader.py) and [stopping proof](proofs/EarlyStop.lean) adapt RockyCode research code under the [included MIT notice](proofs/LICENSE).
- The [diffraction lab](rockyscience/diffractionlab/LICENSE) and [source selection model](rockyscience/source_lab.py) carry RockyCode contributor notices.
- Several [archived studies](experiments/README.md) include their own MIT notices, including [molecular design](experiments/chem_timing/LICENSE), [diffraction](experiments/parity/LICENSE) and [radio interferometry](experiments/observability/radio/LICENSE). Keep those files with the corresponding code.

Lean's `Init.lean` credits Microsoft Corporation, copyright 2014, and names Leonardo de Moura as author. Individual modules credit their respective authors and copyright holders. The Lean distribution provides the Apache License 2.0. Its [license text](notices/Lean-4.32/LICENSE) is copied byte for byte from the installed 4.32.0 release. Preserve this attribution and license with the derived signature index. A separately obtained compiler distribution includes its own bundled-library notices.

When changing a task or instrument, preserve the original snapshot. Record the affected IDs, input digests, toolchain, adapter version, observations and a minimal failing control. Give a scoring change a distinct evaluation version and document which results it affects. For a Lean update, keep the name list explicit, regenerate the types, review the differences and update the corresponding pins and attribution together. Run the check above and the [offline replay](README.md#reproduce-the-paper-offline) before comparing versions.
