"""Reproduce four public examples without any access to model runs."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def launch(folder, script):
    return subprocess.run([sys.executable, "-ISB", script], cwd=HERE / folder, check=True,
                          timeout=180, capture_output=True, text=True).stdout


def record(folder, script, name):
    received = json.loads(launch(folder, script))
    expected = json.loads((HERE / folder / name).read_text())
    if received != expected:
        raise ValueError("Record mismatch in " + folder)
    return received


def main():
    record("photon", "ring.py", "record.json")
    print("Four-cavity ring verified.")
    sky = json.loads(launch("radio", "reproduce.py"))
    template = json.loads((HERE / "radio" / "results.json").read_text())
    if sky["exact_count"] != template["exact_count"]:
        raise ValueError("Band census")
    sample = sky["synthetic_example"]
    if not (sample["distinct_rotation_vectors"] == 16 and sample["local_rank_numerical"] == 65
            and sample["max_visibility_discrepancy"] < 1e-12
            and sample["max_jacobian_discrepancy"] < 1e-12
            and sample["max_derivative_check_error"] < 1e-7
            and sample["min_one_source_midpoint_difference"] > 0.265
            and sample["universal_one_source_midpoint_lower_bound"] > 0.0699):
        raise ValueError("Radio alias example")
    print("Interferometry verified with 16 aliased skies.")
    print(launch("plate", "verify.py").strip())
    launch("polar_verify", "verify.py")
    a = record("cover", "frame_space.py", "counts.json")
    b = record("polar_verify", "census.py", "census.json")
    y = b["combined"]
    if (a["single_cover"], a["full_rank"], a["meets_uncertainty_threshold"]) != (
            y["covers"], y["gain_rank"][3], y["precision_met"]):
        raise ValueError("Pauli census cross-check")
    print("Two exact Pauli censuses agree on coverage, rank and precision.")
    if (HERE / "results" / "recount.py").is_file():
        print(launch("results", "recount.py").strip())


if __name__ == "__main__":
    main()
