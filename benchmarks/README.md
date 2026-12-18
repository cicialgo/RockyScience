# RockyBench-80 Benchmark Records and Table 2 Reproduction

**For Table 2 of the resource paper (`RockyBench-80`, 80 tasks across four disciplines; 640 sessions) and all 273 offline unit checks, run `reproduce.py` from the repository root with Python's standard library:**

```sh
python3 benchmarks/reproduce.py
```

Pass `--tables-only` (`python3 -ISB benchmarks/reproduce.py --tables-only`) to recompute the Table 2 (`RockyBench-80`) paired McNemar $p$-values, joint 12-test step-down Holm adjustments, and saved-only sensitivity checks without running the unit test suite.

- **[RockyBench-80 evaluation counts](rockybench80.json)** cover the unified **80-task, 640-session** evaluation (20 tasks per discipline across formal mathematics, physics, computational chemistry, and social science; `deepseek-flash-1214` at `max` reasoning and `GPT-6.2-Sol` at `medium` effort across `OpenCode 1.15.12`, `OpenScience 2.0.154`, same-host `Vanilla RockyCode`, and `RockyScience` under matched 64-call tool and `acquire` budgets totaling 350 measurement units per workflow).
- **[Public problem archive](rockybench80_public/)** contains the 80 public problem statements, data attachments (`tasks.json`), 160 workflow presentation packets (`public/VRB-*.json` and `public/SRB-*.json`), and SHA-256 digest manifest (`public.sha256`). Held-out grading keys and private test instances are archived separately to preserve blind evaluation.

## Inspect RockyBench-80 tasks in the terminal

From the repository root, launch `python3 -m rockyscience tui` and enter:

```text
list
open RB-P02
data rig_spec.json
view diff
quit
```

`list` shows all 80 `RockyBench-80` tasks (`RB-M01`–`RB-M20`, `RB-P01`–`RB-P20`, `RB-C01`–`RB-C20`, `RB-S01`–`RB-S20`) and their observation budgets. `view V` and `view S` display the standard and instrument-enabled presentations, and `view diff` shows the added Science Pack instructions. [`lab rig`](../LABS.md#resonators) starts a standalone interactive experiment with live simulated measurements and session replay.
