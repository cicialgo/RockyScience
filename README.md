# RockyScience

**A Scientific Workbench for Human–Agent Collaboration and Precise Computation**

[![CI](https://github.com/cicialgo/RockyScience/actions/workflows/ci.yml/badge.svg)](https://github.com/cicialgo/RockyScience/actions/workflows/ci.yml)
[![Open in GitHub Codespaces](https://img.shields.io/badge/Cloud_Demo-GitHub_Codespaces-095D54?logo=github)](https://codespaces.new/cicialgo/RockyScience)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A researcher and an agent can propose a measurement, compare predictions, collect simulated readings and check a claim in the same session. Six interactive labs keep the model and observations together so you can replay the result. Four Science Packs expose domain tools to Python behind a 134-line standard-library contract (`protocol.py`). You can run the examples locally without a model, API key or network connection, launch the live terminal in [GitHub Codespaces](https://codespaces.new/cicialgo/RockyScience), or open the zero-backend [Web Explorer](docs/index.html).

[Six labs](LABS.md) · [Web Explorer](docs/index.html) · [Python examples](examples/README.md) · [Code map](rockyscience/README.md) · [Paper benchmarks](benchmarks/README.md) · [Experiment index](experiments/README.md) · [Sources](SOURCES.md)

**Cloud demo** — Create a [Codespace on main](https://codespaces.new/cicialgo/RockyScience). At `rockyscience[home]>`, enter `lab rig` and then `guide`. If the prompt does not appear, select **Terminal → New Terminal** and run `python3 -ISB deploy/demo.py`. [Startup details](deploy/README.md#github-codespaces)

## Identify six resonators in two readings

Six resonators can occupy six mounts in **720 orders**. Changing the drive frequency alone leaves them indistinguishable. Which mass should you add to each mount, and how should the first reading guide the second?

Use **Python 3.10 or newer** from the repository root. The Python code uses the standard library. No installation is needed. A local **C99 compiler** enables the final power calculation.

```sh
python3 -m rockyscience tui
```

Enter these commands in the workbench. `guide` displays a worked example. Only `acquire` spends a reading.

```text
lab rig
guide
probe {"op":"design"}
acquire {"action":3}
probe {"op":"candidates"}
probe {"op":"design"}
acquire {"action":4}
probe {"op":"candidates"}
```

Setting 3 leaves **four** possible orders. The next design probe predicts that setting 4 will separate all four. The second reading leaves just `[2,4,0,3,1,5]`. With Python alone, type `replay` now to repeat the measurements.

With C99, predict the dissipated power under a new load and submit it rounded to six decimal places.

```text
probe {"op":"simulate","order":[2,4,0,3,1,5]}
check {"order":[2,4,0,3,1,5],"power":0.002845}
submit {"order":[2,4,0,3,1,5],"power":0.002845}
receipt
replay
```

Look for `"measurements_reproduced":2` and `"claim_rechecked":true`. Replay repeats the measurements in a fresh lab, checks the claim and compares receipts. The session lives in memory. Type `quit` to exit.

To run the same experiment as a [Python script](examples/rig_session.py), use `python3 -m examples.rig_session` in your shell. Add `--measure-only` to skip C99. For a complete Python-only check and replay, try [diffraction](LABS.md#diffraction).

## Check both directions of a theorem

In the workbench, open the paper's second example. MX03 (`RB-M03`) asks whether a controller with a decreasing rank exists exactly when an adversary cannot keep the system outside the goal.

```text
lab proof MX03
probe {"search":"Nat"}
probe {"lemma":"skip"}
check {"lemma":"skip","claim":"skip"}
```

The first probe searches local signatures. The second checks only the lemma. The full check asks for both proofs. `skip` deliberately leaves goals open. Without the [pinned Lean 4.32.0 runtime and macOS sandbox](LEAN.md), compilation reports `unavailable`. You can still inspect the statements and search offline.

## Reproduce the paper offline

Run these commands in your shell from the repository root.

```sh
python3 -ISB experiments/rig/rig_audit.py
python3 benchmarks/reproduce.py
```

- **Resonator experiment.** The [integer audit](experiments/rig/README.md) checks all 720 layouts at 15 settings. At bin width 0.002, choosing the second setting after the first reading identifies 579 layouts uniquely. The best fixed pair identifies 396.
- **Table 2 and unit checks.** The [benchmark suite](benchmarks/README.md) recomputes **RockyBench-80** across 640 sessions (78/80 [97.5%] on `deepseek-flash-1214` and 77/80 [96.3%] on `GPT-6.2-Sol` vs. 59/80 and 70/80 for OpenCode 1.15.12, 59/80 and 74/80 for OpenScience 2.0.154, and 66/80 and 73/80 for same-host Vanilla RockyCode; 12-test $p_{\text{Holm}}=0.0008$ vs. external toolkits and $p_{\text{Holm}}=0.0183$ vs. Vanilla RockyCode on `Flash`), then runs the 273 offline checks and five Codespaces launcher tests (`--tables-only` skips the test suite).

## Find the code

| To work on | Start here |
| --- | --- |
| Lab commands, budgets and receipts | [Terminal](rockyscience/terminal.py) → [LabSession](rockyscience/labs.py) → [resonator model](rockyscience/rig_lab.py) |
| Four Science Packs | [Python interface](rockyscience/protocol.py) · [physics](rockyscience/packs/physics_sim/) · [mathematics](rockyscience/packs/math_lean/) · [chemistry](rockyscience/packs/chemistry_mlff/) · [social science](rockyscience/packs/social_evidence/) |
| Your own solver or papers | [Oscillator adapter](examples/02_custom_pack_plugin.py) · [reader input](examples/reader_case.json) · [import and replay](READER.md) |
| Checks and environments | [Tests](tests/) · [full local run](examples/README.md#run-the-local-checks) · [Codespaces and Docker](deploy/README.md) |

Project code (<https://github.com/cicialgo/RockyScience>) uses the [MIT license](LICENSE) and is co-maintained long-term alongside the RockyCode host ecosystem with semantic versioning and automated GitHub Actions [CI](.github/workflows/ci.yml). Keep the [component notices and source attributions](SOURCES.md), including the [Apache 2.0 license](notices/Lean-4.32/LICENSE) for the derived Lean signature index.
