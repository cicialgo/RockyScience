"""Image build only. Stage just the two checked-in C99 kernels."""
from hashlib import sha256
from pathlib import Path
import shutil
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from rockyscience._native import compile_kernel

dest = root / "bin"
dest.mkdir(mode=0o755)
with (dest / "kernels.sha256").open("x", encoding="ascii") as manifest:
    for source in ("physics_sim/kernels.c", "chemistry_mlff/kernels_chem.c"):
        src = root / "rockyscience/packs" / source
        dst = dest / src.stem
        shutil.copyfile(compile_kernel(src), dst)
        dst.chmod(0o555)
        for p in (src, dst):
            print(sha256(p.read_bytes()).hexdigest(), p.relative_to(root).as_posix(), file=manifest)
