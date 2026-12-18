# Workbench code map

The [six labs](../LABS.md) hold experimental state. The [four Science Packs](packs/) expose computations through a common Python interface. A lab can call a pack, use its own model or do both. There is no model client in the experiment loop.

## Follow one measurement

1. [cli.py](cli.py) starts the [terminal](terminal.py). The command `lab rig` creates a [LabSession](labs.py) with a [RigLab](rig_lab.py).
2. `probe {"op":"design"}` calls `two_step` before the first reading. It groups the 720 orders by their predicted bins, then uses `best` to choose a second setting for each group. After a reading, `best` works on the remaining orders only.
3. `acquire {"action":3}` computes a bin with `direct`. The lab records it. The prediction code computes the same observable by eliminating the branch coordinates in `response`. The [integer audit](../experiments/rig/rig_audit.py) cross-checks both calculations.
4. `simulate` calls `nonlinear`, which runs the [C99 solver](packs/physics_sim/kernels.c) twice in `rig_settle` mode. [The native runner](_native.py) compiles local sources in temporary directories and checks the shape and finiteness of returned values.
5. `LabSession.perform` handles draft checks and submission. [Delivery](delivery.py) keeps the accepted bytes. `LabSession.replay` recreates the observations and rechecks the committed claim. See [the runnable session](../examples/rig_session.py) and [tests](../tests/test_lab_sessions.py).

## Find a model or adapter

| Field | Lab implementation | Science Pack |
| --- | --- | --- |
| Mathematics | [Proof selection and replay](proof_lab.py) | [`lean`](packs/math_lean/instrument.py) and [restricted compiler](packs/math_lean/lean_core.py) |
| Physics | [Resonators](rig_lab.py), [magnetic scans](magnetlab/), [diffraction](diffractionlab/) | [`phys`](packs/physics_sim/instrument.py) |
| Chemistry | [Trimer forces](force_lab.py) | [`mlff`](packs/chemistry_mlff/instrument.py) and [force fitting](packs/chemistry_mlff/response.py) |
| Social Science | [Source selection](source_lab.py) | [`scholar`](packs/social_evidence/instrument.py) |

The [registry and protocol](protocol.py) define `status`, `probe` and `verify`. The [loader](loader.py) reads `pack.toml` and imports the adapter. The terminal registers [eight forward calculations](forward/instrument.py) separately for `tour`. See the [oscillator example](../examples/README.md#connect-a-solver) for a minimal extension.

[Public field projection](boundary.py) restricts what an adapter receives in public mode. Keep independent grading outside the solver process. The [archived task browser](../benchmarks/README.md) only exposes published inputs. The [Table 2 benchmark check](../benchmarks/reproduce.py) and [paired workflow comparison](../benchmarks/workbench/reproduce.py) read archived counters directly.

## Maintain a reproducible checkout

The terminal checks selected source and data bytes against [SHA-256 digests](_tui_sources.py). If you intentionally change a pinned module, review the change and update its digest together. Keep runtime files and applicable notices in the [Docker allowlist](../.dockerignore). Run the [local checks](../examples/README.md#run-the-local-checks) and preserve the original [benchmark inputs](../benchmarks/workbench/SHA256SUMS).
