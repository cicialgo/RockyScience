# Experiments and independent checks

Run the shell commands on this page from the repository root. The [Table 2 benchmarks](../benchmarks/README.md) and the [teaching rig](rig/README.md) have separate reproduction commands. The other directories preserve studies with their original assumptions, task IDs and table numbers.

## Check the resonator results

```sh
python3 -ISB examples/05_two_readings.py
python3 -ISB experiments/rig/rig_audit.py
```

The example compares a full linear solve with branch elimination. The [audit](rig/rig_audit.py) recomputes all 10,800 responses using integer arithmetic and checks the binned observations at three resolutions against [the recorded table](rig/results.csv). Both commands need Python 3.10 or newer.

At the paper's width of 0.002, setting 4 alone identifies nine layouts. Choosing it first and adapting optimally identifies 503. Starting with setting 3 identifies only five in one reading, yet permits 579 identifications after the second. The [design plan](rig/Physics-Plan.md) describes the uniform prior and absence of additional noise.

With a C99 compiler, `python3 -ISB experiments/rig/nonlinear_spot.py` compares the [power prediction](../LABS.md#resonators) with a separate fifth-order integrator. The [nonlinear study](rig/README.md#separate-nonlinear-prediction) also checks sensitivity to the settling time.

## Find a related study

| Research question | Explore in the workbench | Inspect the calculation |
| --- | --- | --- |
| When should measurements become available? | [Plan a sequence](../PLANNING.md) | [Three readings](feedback/README.md) · [molecular design](chem_timing/README.md) · [source timing](source_timing/README.md) · [formal results](lean_timing/README.md) |
| Can a scan policy correct one error? | [Magnet lab](../rockyscience/magnetlab/README.md) | [Fixed panels](transfer/README.md) · [feedback schedules](schedules/README.md) · [independent check](doublecheck/README.md) |
| What can an instrument distinguish? | [Eight instruments](../INSTRUMENTS.md) · [diffraction](../rockyscience/diffractionlab/README.md) | [Observability](observability/README.md) · [diffraction rank](parity/README.md) |
| Can an experiment guarantee a bound? | [Uncertainty examples](robust/README.md) · [Lorenz-96](../FORECAST.md) | [Flow control](porous_control/flow/README.md) · [conditional proof](porous_control/theorem/README.md) |
| Can feedback save a scan? | [Four instruments](../CAMPAIGN.md) · [one bit](../FEEDBACK.md) · [scan choices](../PREFIX.md) · [policy replay](../POLICY.md) | [Calibration designs](campaign/README.md) · [third-scan comparison](campaign/manybody/Selection.md) |
| When can a reader stop? | [Fixed scores](../READER.md) · [changing scores](../RESCORING.md) · [statistical inference](../INFERENCE.md) | [Web study](web/README.md) · [source list](../WEB-SOURCES.md) · [citation proof](../proofs/EarlyStop.lean) |

The Web study's historical Table 2 counts evidence displays. Use [the benchmark records](../benchmarks/README.md) for the resource paper's Table 2 (`RockyBench-80`).

## Replay the archived studies

With Python 3.11 or later, run the [archive driver](replay.py) offline.

```sh
python3 -ISB experiments/replay.py
```

The driver runs numerical checks and reconstructs earlier aggregate tables from released records. It skips formal proofs by default. To include the schedule, uncertainty, campaign and flow proofs, set `LEAN` to the absolute path of an existing Lean 4.32.0 binary and run `python3 -ISB experiments/replay.py --lean "$LEAN"`. The [sandboxed citation proof](../LEAN.md#live-runtime) has its own command.

The driver omits the two commands at the top of this page and recounts the public diagnostic studies offline without external model calls.
