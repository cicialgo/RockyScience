"""Read-only image adapter. Never look up a compiler or accept binary paths from a caller."""
from hashlib import sha256
from pathlib import Path
import sys

if sys.argv[1:]:
    raise SystemExit("The public image accepts no flags")
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "deploy"))
import demo
demo.clean()
from rockyscience import _native

sources = {root / "rockyscience/packs" / name for name in
           ("physics_sim/kernels.c", "chemistry_mlff/kernels_chem.c")}
pins = dict(line.split()[::-1] for line in (root / "bin/kernels.sha256").read_text("ascii").splitlines())


def image_kernel(source):
    if source not in sources:
        raise RuntimeError("Unknown kernel")
    exe = root / "bin" / source.stem
    for path in (source, exe):
        key = path.relative_to(root).as_posix()
        if path.resolve() != path or sha256(path.read_bytes()).hexdigest() != pins.get(key):
            raise RuntimeError("Image kernel mismatch")
    return exe


# Only this process uses the sealed build products. The local CLI always compiles.
_native.compile_kernel = image_kernel
raise SystemExit(demo.run())
