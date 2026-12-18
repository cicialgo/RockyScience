#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
PYTHON_BIN="${PYTHON:-python3}"
"$PYTHON_BIN" -ISB -c 'import sys
if sys.version_info < (3, 10):
    sys.exit("RockyScience requires Python 3.10+. Set PYTHON to a compatible interpreter.")'

echo "[1/4] Identifying six resonators and replaying the claim (requires C99)"
"$PYTHON_BIN" -ESB -m examples.rig_session

echo "[2/4] Comparing the four Science Packs and running the examples"
"$PYTHON_BIN" -ESB -m rockyscience quickstart
"$PYTHON_BIN" -ESB -m examples.01_quickstart_tour
"$PYTHON_BIN" -ESB -m examples.02_custom_pack_plugin
"$PYTHON_BIN" -ESB -m examples.03_mlff_i_optimal_design
"$PYTHON_BIN" -ESB -m examples.04_evidence_voi_and_stop
"$PYTHON_BIN" -ISB examples/05_two_readings.py
"$PYTHON_BIN" -ISB examples/06_force_fit.py

echo "[3/4] Recomputing Table 2 (RockyBench-80)"
"$PYTHON_BIN" -ISB benchmarks/reproduce.py --tables-only

echo "[4/4] Running the regression suite"
"$PYTHON_BIN" -ESB -m unittest discover -s tests -p "test_*.py" -v
