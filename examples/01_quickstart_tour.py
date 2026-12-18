"""Example 01: End-to-end 4-domain probe & One-Way Verification Boundary tour."""
from __future__ import annotations
from rockyscience import InstrumentRegistry
from rockyscience.cli import build_demo_cases


def main() -> None:
    registry = InstrumentRegistry(include_user=False)
    print("Discovered domains:", registry.domains())
    for case in build_demo_cases():
        spec = case["spec"]
        valid_verdict = registry.verify(case["valid"], spec, mode="held_out")
        if valid_verdict.evidence_tier == "unavailable":
            print(f"[SKIP] {case['task_id']} · {valid_verdict.summary}")
            continue
        control_verdict = registry.verify(case["false_green"], spec, mode="held_out")
        print(f"\n[{case['task_id']}] {case['title']}")
        print(f"  Valid candidate  -> public={valid_verdict.public_pass}, strong={valid_verdict.strong_pass}: {valid_verdict.summary}")
        print(f"  False-green ctrl -> public={control_verdict.public_pass}, strong={control_verdict.strong_pass}: {control_verdict.summary}")


if __name__ == "__main__":
    main()
