"""Strict numeric inputs and local C99 execution for the built-in instruments."""
from __future__ import annotations

import atexit
import hashlib
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading


def number(value, *, minimum=None, maximum=None) -> float:
    if type(value) not in (float, int):
        raise ValueError("Expected a finite real number.")
    try:
        x = float(value)
    except OverflowError:
        raise ValueError("Number exceeds instrument precision.") from None
    if not math.isfinite(x) or (minimum is not None and x < minimum) or (maximum is not None and x > maximum):
        raise ValueError("Number outside the instrument domain.")
    return x


def integer(value, minimum=1, maximum=None) -> int:
    if type(value) is not int or value < minimum or (maximum is not None and value > maximum):
        raise ValueError("Expected an integer within the permitted range.")
    return value


def vector(values, size, **bounds) -> list[float]:
    if not isinstance(values, (list, tuple)) or len(values) != size:
        raise ValueError(f"Expected a vector of length {size}.")
    return [number(x, **bounds) for x in values]


_LOCK = threading.Lock()
_FLAGS = ("-std=c99", "-O2", "-fno-fast-math", "-ffp-contract=off")
_BUILDS = {}


def compile_kernel(source: Path) -> Path:
    """Only reuse executables built here, in private random temporary directories."""
    requested = os.environ.get("CC")
    cc = shutil.which(requested) if requested else (shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"))
    if not cc:
        raise RuntimeError("A local C99 compiler is required.")
    if source.is_symlink() or not source.is_file():
        raise RuntimeError("Missing local kernel source.")
    code = source.read_bytes()
    key = (source, hashlib.sha256(code).digest(), cc, hashlib.sha256(Path(cc).read_bytes()).digest(), _FLAGS)
    with _LOCK:
        if key in _BUILDS:
            directory, path, expected = _BUILDS[key]
            if (path.resolve() == path and path.is_file() and os.access(path, os.X_OK)
                    and hashlib.sha256(path.read_bytes()).digest() == expected):
                return path
        directory = tempfile.TemporaryDirectory(prefix="rockyscience-")
        path = Path(directory.name).resolve() / source.stem
        try:
            # Feed exactly the source bytes fingerprinted above to the compiler.
            proc = subprocess.run([cc, *_FLAGS, "-x", "c", "-", "-lm", "-o", str(path)],
                                  input=code, capture_output=True, timeout=30)
            if proc.returncode or not path.is_file() or path.is_symlink():
                raise RuntimeError("C99 instrument compilation failed.")
            path.chmod(0o700)
            _BUILDS[key] = (directory, path, hashlib.sha256(path.read_bytes()).digest())
            atexit.register(directory.cleanup)
        except BaseException:
            directory.cleanup()
            raise
        return path


def kernel_rows(binary: Path, args: list[str], payload: str, widths: list[int]) -> list[list[float]]:
    proc = subprocess.run([str(binary), *args], input=payload.encode("ascii"),
                          capture_output=True, timeout=30, check=True)
    lines = proc.stdout.splitlines()
    if len(lines) != len(widths):
        raise RuntimeError("Missing or extra kernel output.")
    try:
        return [vector([float(v) for v in line.split()], size) for line, size in zip(lines, widths)]
    except ValueError:
        raise RuntimeError("Malformed or nonfinite kernel output.") from None
