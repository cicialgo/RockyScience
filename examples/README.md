# Run the examples

Run the shell commands from the repository root with Python 3.10 or newer. The examples use the bundled packs and synthetic inputs. They do not call a model or fetch data.

## Follow one experiment from Python

```sh
python3 -m examples.rig_session --measure-only
python3 -m examples.rig_session
```

The first command needs only Python. The second also needs a C99 compiler. In [rig_session.py](rig_session.py), the planner sees each reading before choosing the next setting. The script takes the order from the last candidate list and the power from a new simulation. It never looks up the specimen index.

| Step | What to look for |
| --- | --- |
| Setting 3 | Bins `[-10, -13]` leave four candidates |
| Setting 4 | Bins `[2, -6]` leave one candidate |
| Measurements only | Two readings reproduced, `claim_rechecked` is false |
| Full run | Power near 0.00284477545, a passing check and the same receipt digest on replay |

To try a different design, open [the terminal lab](../LABS.md#resonators) and choose a different first action. The [integer audit](../experiments/rig/README.md) evaluates every possible layout.

## Choose an example

| Shell command | What it tests | Extra tools |
| --- | --- | --- |
| `python3 -m examples.01_quickstart_tour` | [Four teaching cases](01_quickstart_tour.py) pair a valid answer with one that passes only the preliminary check | Live Lean for the proof case |
| `python3 -m examples.02_custom_pack_plugin` | [Two Euler integrators](02_custom_pack_plugin.py) pass at 10 steps. Only symplectic Euler passes at 1,000 | None |
| `python3 -m examples.03_mlff_i_optimal_design` | [Choose six sites](03_mlff_i_optimal_design.py) and compare prediction variance for two design criteria | None |
| `python3 -m examples.04_evidence_voi_and_stop` | [Rank 18 simulated items](04_evidence_voi_and_stop.py) and see how source dependence changes a decision | None |
| `python3 -ISB examples/05_two_readings.py` | [Compare two solvers](05_two_readings.py) and count identifiable layouts at three resolutions | None |
| `python3 -ISB examples/06_force_fit.py` | [Fit a synthetic 16-atom model](06_force_fit.py) and test 48 force components at a second geometry | C99 |

For the [reader example](reader_case.json), follow [the import and replay guide](../READER.md). A margin of four produces abstention after four reads. A margin of two produces a citation after six. Replace the fictional studies with your own permitted passages, locations and scores.

## Connect a solver

Each [Science Pack](../rockyscience/packs/) implements [`PackAdapter`](../rockyscience/protocol.py). The [oscillator example](02_custom_pack_plugin.py) creates a temporary `pack.toml`, names an adapter class in `entrypoint` and passes its parent directory to `InstrumentRegistry(extra_dirs=[...], include_user=False)`.

| Method | Role | Example in the oscillator adapter |
| --- | --- | --- |
| `status(workspace)` | Report readiness and supported calculations | Advertise energy drift |
| `probe(request, history)` | Compute a quantity for a proposed input | Measure peak drift over 10 steps |
| `verify(submission, spec, mode=...)` | Check a proposed result against the specified criteria | Extend the check to 1,000 steps in `held_out` mode |

The registry exposes `status_all()`, `probe(domain, request)` and `verify(submission, spec)`. The terminal and these examples use built-ins unless a directory is explicitly provided. By default the Python registry and the `packs`, `probe` and `verify` CLI commands also discover local packs under `$ROCKYSCIENCE_HOME/packs` or `~/.rockyscience/packs`. Adapters execute Python on import. Use only reviewed code and set `include_user=False` for repeatable runs.

### See why a preliminary pass can be misleading

Run this Python snippet from the repository root. The public check tests the bulk gap. The stronger check also tests the topological phase.

```python
from rockyscience import InstrumentRegistry

tools = InstrumentRegistry(include_user=False)
spec = {"domain": "phys", "public_config": {
    "task_type": "kitaev_topological", "t": 1.0, "delta": 0.8,
    "min_bulk_gap": 0.40,
}}
candidate = {"mu": 2.6}
public = tools.verify(candidate, spec, mode="public")
assert public.public_pass and not public.strong_pass
assert tools.verify(candidate, spec, mode="held_out").is_false_green
assert tools.verify({"mu": 1.0}, spec, mode="held_out").strong_pass
```

A false green requires a public pass and a completed stronger check that fails. An unavailable verifier establishes neither. The [teaching criteria](../rockyscience/cli.py) are visible in the source so you can inspect both public and `held_out` checks locally.

### Compare two demo answers

Start `python3 -m rockyscience tui` and enter these lines.

```text
demo phys
probe {"op":"kitaev_chain","mu":1}
check {"mu":1}
submit {"mu":1}
receipt
race [{"mu":1},{"mu":2.6}]
vote A
quit
```

The demo stores submitted bytes in memory. Its receipt records a task, revision, length and digest without awarding a verdict. The comparison shuffles A and B. A vote reveals the order without replacing the saved answer. [Lab submission](../LABS.md#how-a-session-works) has a stronger condition and closes only on a passing check.

For integrations, [Delivery](../rockyscience/delivery.py) keeps two virtual paths. Dispatch operations returned by `write("request.json", raw)` separately. Only `write("result.json", raw)` can replace the answer after JSON and field validation. Call `finish()` to close both paths.

## Run the local checks

Use `python3 -m rockyscience quickstart` for a short tour. If C99 is unavailable, it uses the analytic Kitaev calculation and skips the optics probe. Missing live Lean is reported separately.

With Bash and a local C99 compiler, run the [full script](../quickstart.sh) from the source root.

```sh
bash quickstart.sh
```

This runs the resonator session, pack tour, all six numbered examples, the paper benchmark and the regression suite. Set `PYTHON` to the path of an existing Python 3.10+ executable if `python3` points to an older version. To run the tests alone, use `python3 -B -m unittest discover -s tests -v`. For checks that must fail when live Lean is missing, use [the proof commands](../LEAN.md#live-runtime).
