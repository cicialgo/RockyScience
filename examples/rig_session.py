"""Identify a resonator layout, check a power prediction and replay the session."""
import argparse
import json

from rockyscience.labs import LabSession


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure-only", action="store_true",
                        help="Replay the two readings without compiling the C99 solver.")
    args = parser.parse_args()
    lab = LabSession("rig")

    def perform(command, **payload):
        return lab.perform(command, json.dumps(payload, separators=(",", ":")))

    for _ in range(2):
        plan = perform("probe", op="design")
        reading = perform("acquire", action=plan["action"])
        candidates = perform("probe", op="candidates")
        print("Setting", plan["action"], "→ bins", reading["bins_re_im"],
              "→ remaining layouts", candidates["count"])

    if candidates["count"] != 1:
        raise RuntimeError("The two readings did not isolate one layout.")
    order = candidates["first_six"][0]
    print("Identified order", order)

    if not args.measure_only:
        try:
            simulation = perform("probe", op="simulate", order=order)
        except RuntimeError as exc:
            raise SystemExit(f"Power simulation failed. {exc} Use --measure-only to replay just the readings.") from exc
        print("Mean dissipated power", simulation["dissipation"])
        claim = {"order": order, "power": round(simulation["dissipation"], 6)}
        check = perform("check", **claim)
        print("Public check", check)
        if not check["pass"]:
            raise RuntimeError("Power prediction failed the public check.")
        saved = perform("submit", **claim)
        print("Receipt", saved["receipt"]["trace_sha256"])

    print("Replay", lab.replay())


if __name__ == "__main__":
    main()
