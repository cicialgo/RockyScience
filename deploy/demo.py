"""Start only the built-in public TUI. No shell, model backend or user pack path."""
import os
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]


def clean(root=ROOT):
    if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
        raise SystemExit("Use python3 -ISB deploy/demo.py")
    os.environ.clear()
    os.environ.update(PATH="/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
                      HOME="/nonexistent", LANG="C.UTF-8", LC_ALL="C")
    sys.path.insert(0, str(root))


def run_codespaces():
    """Keep the public terminal's permission checks on shared workspace mounts."""
    from io import BytesIO
    import stat
    import subprocess
    import tempfile
    import zipfile

    # GitHub may mount the checkout with 0777 directories and 0666 files.
    # Use committed files only, without changing the checkout.
    with tempfile.TemporaryDirectory(prefix="rockyscience-demo-", dir="/tmp") as tmp:
        clean(Path(tmp).resolve())
        try:
            data = subprocess.check_output(
                ["git", "archive", "--format=zip", "HEAD", "--",
                 "rockyscience", "benchmarks/rockybench80_public"], cwd=ROOT)
            with zipfile.ZipFile(BytesIO(data)) as archive:
                for item in archive.infolist():
                    path = Path(item.filename)
                    if (path.is_absolute() or ".." in path.parts
                            or stat.S_ISLNK(item.external_attr >> 16)):
                        raise RuntimeError("Unsafe demo archive entry.")
                    # /tmp can have a default ACL that overrides the umask.
                    # Set the modes on the private copy before any imports.
                    extracted = Path(archive.extract(item, tmp))
                    extracted.chmod(0o700 if item.is_dir() else 0o600)
            from rockyscience._tui_sources import check_sources
            check_sources()
        except (OSError, subprocess.CalledProcessError, zipfile.BadZipFile, RuntimeError) as exc:
            raise SystemExit(f"Cannot prepare the Codespaces demo from Git HEAD: {exc}") from None
        print("Codespaces demo uses the current Git commit. Uncommitted edits are excluded.")
        return run()


def run():
    from rockyscience.packs.physics_sim.instrument import ensure_physics_binary
    from rockyscience.packs.chemistry_mlff.instrument import ensure_chem_binary
    from rockyscience import terminal
    # Temporary compiler outputs are scoped to this interpreter. Keep it alive.
    ensure_physics_binary()
    ensure_chem_binary()
    print("C99 physics and chemistry ready. Try lab rig, paper 4 or open RB-P02.")
    return terminal.run(SimpleNamespace(tasks=str(terminal.DEFAULT_TASKS)))


if __name__ == "__main__":
    if sys.argv[1:] == ["--codespaces"]:
        if os.environ.get("CODESPACES") != "true":
            raise SystemExit(0)
    elif sys.argv[1:]:
        raise SystemExit("No input paths or commands accepted")
    if os.environ.get("CODESPACES") == "true":
        raise SystemExit(run_codespaces())
    clean()
    raise SystemExit(run())
