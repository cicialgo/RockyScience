"""Single offline entry point for public timing studies and aggregate paper tables."""
import argparse
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def run(path, *args):
    script = HERE / path
    print("\nChecking", script.name, "in", script.parent.name, flush=True)
    result = subprocess.run([sys.executable, "-ISB", str(script), *args],
                            cwd=script.parent, stdin=subprocess.DEVNULL, check=True,
                            stdout=subprocess.PIPE, timeout=600)
    return result.stdout.decode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, help="absolute path to an existing Lean 4.32.0 binary")
    args = parser.parse_args()
    if args.lean:
        if not args.lean.is_absolute() or not args.lean.is_file():
            parser.error("Expected an absolute path to a Lean binary.")
        print(run("lean_timing/check.py", str(args.lean)))
    else:
        print("Lean proof skipped. Pass --lean /path/to/lean to check the proof.")
    import json
    for program, expected in (("parity/reproduce.py", "counts.json"),
                              ("parity/certificate.py", "certificate.json"),
                              ("parity/crosscheck.py", "crosscheck.json"),
                              ("transfer/transfer.py", "certificate.json")):
        result = run(program)
        if json.loads(result) != json.loads((HERE / Path(program).parent / expected).read_text()):
            raise ValueError("Public science certificate mismatch in " + program)
    print(run("transfer/verify.py"))
    print(run("schedules/reproduce.py"))
    run("doublecheck/independent.py")
    print("The two feedback schedules and the unique first two-scan panel agree.")
    print(run("observability/reproduce.py"))
    print(run("robust/reproduce.py", *(["--lean",str(args.lean)] if args.lean else [])))
    print(run("campaign/reproduce.py", *(["--lean",str(args.lean)] if args.lean else [])))
    print(run("campaign/manybody/prefix.py"))
    print(run("campaign/manybody/selection.py"))
    print(run("campaign/manybody/commands.py"))
    for audit in ("binary_check", "menu_check", "oracle_check"):
        run(f"campaign/manybody/{audit}.py", str(ROOT))
        print(audit, "passed.")
    choices = json.loads(run("campaign/manybody/verify_choices.py"))
    print(len(choices["menus"]), "binary tables checked on", choices["scenarios"], "cases.")
    print(run("porous_control/verify.py", *(["--lean",str(args.lean)] if args.lean else [])))
    print(run("feedback/timing.py"))
    print(run("feedback/verify.py"))
    print(run("chem_timing/reproduce.py"))
    table = run("source_timing/calculate.py")
    if table.splitlines() != (HERE / "source_timing/results.csv").read_text().splitlines():
        raise ValueError("The report schedule table changed.")
    print(run("source_timing/verify.py"))
    print(run("web/test_reproduce.py"))
    print(run("web/reproduce.py"))
    print(run("web/recount_drift.py"))
    print(run("../benchmarks/reproduce.py", "--tables-only"))
    print("Public numerical studies and aggregate tables verified.")
    if args.lean:
        print("The Lean feedback-schedule proof and its finite examples also passed.")


if __name__ == "__main__":
    main()
