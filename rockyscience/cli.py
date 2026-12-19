"""Command-line interface for RockyScience (`rockyscience` / `python3 -m rockyscience`)."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Sequence

from .protocol import InstrumentRegistry
from .boundary import load_object
from .reader import read_file


def _bounded_object(text: str) -> dict:
    """Keep oversized or deeply nested JSON from crashing the CLI."""
    try:
        return load_object(text)
    except (RecursionError, UnicodeError) as exc:
        raise ValueError(f"Invalid JSON input: {exc}") from None


def _argument(raw: str) -> dict:
    """Parse inline JSON before attempting a filesystem lookup on a long string."""
    if raw.lstrip().startswith(("{", "[")):
        return _bounded_object(raw)
    # Regular file only, no symlinks, at most 1 MiB: the same policy as
    # the interactive reader's passage and catalog inputs.
    return _bounded_object(read_file(Path(raw), 1 << 20).decode("utf-8"))


def build_demo_cases(registry: InstrumentRegistry | None = None) -> list[dict]:
    """Four representative domain tasks pairing valid solutions against plausible false-green controls."""
    lean_template = (
        "theorem aux (n : Nat) : n + 0 = n := by\n"
        "  <<LEMMA>>\n"
        "#print axioms aux\n"
        "\n"
        "theorem claim (a b : Nat) : (a + 0) + (b + 0) = b + a := by\n"
        "  <<CLAIM>>\n"
        "#print axioms claim\n"
    )
    # 30 synthetic observations in paired bins, with heaping at |x| < 0.10.
    rdd_samples = []
    for k in range(1, 16):
        xr = 0.04 * k
        xl = -0.04 * k
        yr = (2.25 if xr < 0.10 else 1.50) + 0.8 * xr - 0.35 * xr * xr
        yl = 0.0 + 0.8 * xl + 0.35 * xl * xl
        rdd_samples.append({"x": xl, "y": yl})
        rdd_samples.append({"x": xr, "y": yr})

    experiment = dict(samples=rdd_samples, donut_radius=0.10, bandwidth=0.62, max_curvature=0.70)
    reg = registry or InstrumentRegistry(include_user=False)
    observed = reg.probe("scholar", {"op": "honest_donut_rdd", **experiment})
    estimate = {key: observed[key] for key in ("tau_hat", "ci_low", "ci_high")}
    return [
        {
            "task_id": "DEMO-LEAN-01",
            "title": "Two-Stage Commutative Nat Proof & Transitive Axiom Audit",
            "spec": {"task_id": "DEMO-LEAN-01", "domain": "lean", "public_config": {"template": lean_template}},
            "valid": {"lemma": "simp", "claim": "rw [aux a, aux b]\nexact Nat.add_comm a b"},
            "false_green": {"lemma": "simp", "claim": "rw [aux a, aux b]"},
        },
        {
            "task_id": "DEMO-PHYS-01",
            "title": "1D Kitaev Superconductor Bulk-Gap vs Topological Winding Gate",
            "spec": {"domain": "phys", "public_config": {"task_type": "kitaev_topological", "t": 1.0, "delta": 0.8, "min_bulk_gap": 0.40}},
            "valid": {"mu": 1.10, "t": 1.0, "delta": 0.8},
            "false_green": {"mu": 2.60, "t": 1.0, "delta": 0.8},
        },
        {
            "task_id": "DEMO-MLFF-01",
            "title": "Anharmonic Force-Field Calibration & Velocity-Verlet NVE Conservation",
            "spec": {
                "domain": "mlff",
                "public_config": {"harmonic_prior": [4.0, -1.2, 0.8, 0.0], "max_low_temp_rmse": 0.06},
                "held_out": {"true_coeffs": [4.0, -1.2, 0.8, 0.45], "max_high_temp_rmse": 0.05, "max_nve_drift": 1e-3},
            },
            "valid": {"coeffs": [4.0, -1.2, 0.8, 0.44], "nonconservative_leak": 0.0},
            "false_green": {"coeffs": [4.0, -1.2, 0.8, -0.55], "nonconservative_leak": 0.04},
        },
        {
            "task_id": "DEMO-SCHOLAR-01",
            "title": "Closed-Pool Grounding & Bias-Aware Honest Donut-RDD Identification",
            "spec": {
                "domain": "scholar",
                "public_config": {"pool_ids": ["NBER-28411", "NBER-30192", "NBER-31044"], "max_ci_width": 2.0, **experiment},
                "held_out": {"true_tau": 1.50, "min_honest_ci_width": 0.16, "max_tau_error": 0.10},
            },
            "valid": {"evidence_ids": ["NBER-28411", "NBER-31044"], **estimate},
            "false_green": {"evidence_ids": ["NBER-28411"], "tau_hat": 2.12, "ci_low": 2.04, "ci_high": 2.20},
        },
    ]


def cmd_packs(args: argparse.Namespace) -> int:
    reg = InstrumentRegistry()
    statuses = reg.status_all(Path.cwd())
    rows = []
    for dom, pack in reg.packs().items():
        st = statuses[dom]
        rows.append(
            {
                "domain": dom,
                "pack": pack.name,
                "origin": pack.origin,
                "ready": st.ready,
                "capabilities": list(st.capabilities),
                "summary": st.summary,
            }
        )
    if args.json:
        print(json.dumps(rows, indent=2))
        return 0
    print("RockyScience Registered InstrumentPacks:")
    for r in rows:
        state = "READY" if r["ready"] else "DEGRADED"
        print(f"  [{state}] {r['domain']:<8} ({r['pack']}, {r['origin']}): {r['summary']}")
        print(f"          capabilities: {', '.join(r['capabilities'])}")
    return 0


def cmd_quickstart(args: argparse.Namespace) -> int:
    reg = InstrumentRegistry(include_user=False)
    print("=" * 78)
    print("RockyScience One-Click Quickstart: Instrument Discovery & False-Green Audit")
    print("=" * 78)
    statuses = reg.status_all(Path.cwd())
    for dom, st in statuses.items():
        print(f"  * [{dom:<7}] {st.summary}")
    print("-" * 78)

    # Demonstrate active probes across all 4 domains
    lean_hits = reg.probe("lean", {"op": "search", "query": "Nat add_comm", "top_k": 2})
    voi_res = reg.probe("scholar", {"op": "voi_correlated_sources"})
    print(f"  [Probe:lean]    Top Init signature hit: {lean_hits['matches'][0]['name'] if lean_hits['matches'] else 'n/a'}")
    if "optics_171k" in statuses["phys"].capabilities:
        phys_res = reg.probe("phys", {"op": "optics_171k", "layers_nm": [75.0, 52.0] * 12, "slice": "nominal"})
        print(f"  [Probe:phys]    24-layer nominal R(450nm)={phys_res['nominal_R_450nm']:.4f}, 1-R(640nm)={phys_res['nominal_1mR_640nm']:.4f}")
    else:
        print("  [SKIP] optics_171k requires the C99 physics kernel.")
        chain = reg.probe("phys", {"op": "kitaev_chain", "mu": 1.1, "t": 1.0, "delta": 0.8})
        print(f"  [Probe:phys]    Kitaev chain bulk gap={chain['bulk_gap']:.4f}, winding={chain['winding_number']}")
    print(
        f"  [Probe:scholar] Identical posterior={voi_res['posteriors_identical']} -> "
        f"Net0 picks {voi_res['net0_optimal_next_source']}, Net1 picks {voi_res['net1_optimal_next_source']}"
    )
    print("-" * 78)

    # Verify One-Way Verification Boundary across 4 domain tasks
    all_ok = True
    skipped = 0
    for case in build_demo_cases(reg):
        spec = case["spec"]
        dom = spec["domain"]
        if dom == "lean" and not statuses[dom].ready:
            skipped += 1
            print(f"  [SKIP] {case['task_id']} · {statuses[dom].summary}")
            continue
        v_pub = reg.verify(case["valid"], spec, mode="public")
        v_held = reg.verify(case["valid"], spec, mode="held_out")
        fg_pub = reg.verify(case["false_green"], spec, mode="public")
        fg_held = reg.verify(case["false_green"], spec, mode="held_out")

        case_ok = (
            v_pub.public_pass
            and v_held.strong_pass
            and fg_pub.public_pass
            and fg_held.is_false_green
            and not fg_pub.is_false_green
        )
        all_ok = all_ok and case_ok
        badge = "PASS" if case_ok else "WARN"
        print(
            f"  [{badge}] {case['task_id']:<15} | valid: pub={v_pub.public_pass} held={v_held.strong_pass} "
            f"| control: pub={fg_pub.public_pass} held={fg_held.strong_pass} (false_green={fg_held.is_false_green})"
        )
    print("=" * 78)
    print(f"Quickstart checked {4-skipped}/4 domains, skipped {skipped}." if all_ok else "Quickstart failed.")
    return 0 if all_ok else 1


def cmd_probe(args: argparse.Namespace) -> int:
    reg = InstrumentRegistry()
    req = load_object(args.request)
    try:
        res = reg.probe(args.domain, req)
    except (RuntimeError, subprocess.SubprocessError) as exc:
        raise ValueError(str(exc)) from exc
    print(json.dumps(res, indent=2, allow_nan=False))
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    reg = InstrumentRegistry()
    spec, sub = _argument(args.spec), _argument(args.submission)
    try:
        verdict = reg.verify(sub, spec, mode=args.mode)
    except (RuntimeError, subprocess.SubprocessError) as exc:
        raise ValueError(str(exc)) from exc
    print(json.dumps({**verdict.to_dict(), "badge": verdict.badge, "false_green": verdict.is_false_green}, indent=2, allow_nan=False))
    return 0


def cmd_tui(args: argparse.Namespace) -> int:
    if args.tasks is None and os.environ.get("CODESPACES") == "true":
        root = Path(__file__).resolve().parents[1]
        demo = root / "deploy" / "demo.py"
        if (root / ".git").exists() and demo.is_file():
            return subprocess.call([sys.executable, "-ISB", str(demo)])
    from .terminal import run
    return run(args)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="rockyscience",
        description="RockyScience: A Scientific Workbench for Human-Agent Collaboration and Precise Computation.",
    )
    sub = parser.add_subparsers(dest="command")
    term = sub.add_parser("tui", help="Explore public tasks, run instruments and compare two candidates.")
    term.add_argument("--tasks", help="Path to the public RockyBench-80 tasks.json file.")
    term.set_defaults(func=cmd_tui)

    p_qs = sub.add_parser("quickstart", help="Compile C99 kernels, probe all 4 domain packs, and run false-green verification tour.")
    p_qs.set_defaults(func=cmd_quickstart)

    p_packs = sub.add_parser("packs", help="List discovered built-in and user InstrumentPacks and their toolchain status.")
    p_packs.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_packs.set_defaults(func=cmd_packs)

    p_probe = sub.add_parser("probe", help="Execute a domain instrument probe from JSON.")
    p_probe.add_argument("domain", help="Target domain (lean, phys, mlff, scholar).")
    p_probe.add_argument("--request", required=True, help="JSON object payload for probe().")
    p_probe.set_defaults(func=cmd_probe)

    p_ver = sub.add_parser("verify", help="Verify a candidate submission in public (check) or held_out (grade) mode.")
    p_ver.add_argument("--spec", required=True, help="Task spec JSON string or file path.")
    p_ver.add_argument("--submission", required=True, help="Submission JSON string or file path.")
    p_ver.add_argument("--mode", choices=("public", "held_out"), default="public")
    p_ver.set_defaults(func=cmd_verify)

    args = parser.parse_args(list(argv) if argv is not None else None)
    if not getattr(args, "command", None):
        return cmd_quickstart(args)
    try:
        return int(args.func(args))
    except (OSError, KeyError, ValueError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
