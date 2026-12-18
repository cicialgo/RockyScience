"""Start only the built-in public TUI. No shell, model backend or user pack path."""
import os
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]


def clean():
    if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
        raise SystemExit("Use python3 -ISB deploy/demo.py")
    os.environ.clear()
    os.environ.update(PATH="/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
                      HOME="/nonexistent", LANG="C.UTF-8", LC_ALL="C")
    sys.path.insert(0, str(ROOT))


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
    clean()
    raise SystemExit(run())
