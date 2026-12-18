# Which observation should come next?

Start `python3 -m rockyscience tui` at the repository root with Python 3.10 or later. These planning examples run offline and use only the Python standard library. They operate on explicit hypotheses. They do not read a live lab, spend observations, inspect a hidden build or submit an answer. In a separate experiment you would acquire each recommended batch and enter its actual readings.

## Choose reports that may share a source

Run these commands one at a time.

```text
plan N2 4
plan N2 2+1+1
plan N2 2+1+1 10
plan N2 2+1+1 10 0
plan N2 2+1+1 10 1
plan N2 2+1+1 10 0 1
```

The first schedule commits to four purchases. The second lets the analyst act after two reports and again after three. For N2, read reports 0 and 4 first. Suppose their bits are 1 and 0 in that order. The next choice is 1. If its bit is 0, select report 3. If its bit is 1, select report 5. The final example follows the first branch and publishes decision 2. All IDs start at zero. The two branches describe different possible histories. Each call recomputes the optimal policy from the start.

The risk of a four-report commitment is 1.5097189964 under N2. The 2+1+1 plan gives 1.50646665208, tying fully sequential planning. These are prior averages. A particular observation can increase conditional risk. Try N0, N1 and I for different upstream sharing assumptions. The [source study](experiments/source_timing/README.md) includes the prior, error rates, asymmetric loss table and all 32 schedule comparisons. The terminal builds the full 1,024-world joint table with integer weights from the same model. The initial batch and subsequent steps are selected without knowing the study's synthetic report outcomes.

## Use a scenario table of your own

A researcher has three sensors and can afford two readings. Rows describe four equally weighted worlds. Sensor 0 distinguishes two groups. Sensor 1 separates the first group, and sensor 2 separates the second. Some reporting errors carry higher loss than others.

```text
plan {"weights":[1,1,1,1],"readings":[[0,0,0],[0,1,0],[1,0,0],[1,0,1]],"loss":[[0,2,1,2],[2,0,2,2],[1,2,0,2],[2,2,2,0]],"blocks":[2]}
plan {"weights":[1,1,1,1],"readings":[[0,0,0],[0,1,0],[1,0,0],[1,0,1]],"loss":[[0,2,1,2],[2,0,2,2],[1,2,0,2],[2,2,2,0]],"blocks":[1,1]}
plan {"weights":[1,1,1,1],"readings":[[0,0,0],[0,1,0],[1,0,0],[1,0,1]],"loss":[[0,2,1,2],[2,0,2,2],[1,2,0,2],[2,2,2,0]],"blocks":[1,1],"observed":[[1]]}
```

With a single batch, the unique optimum is sensors 1 and 2, expected loss 1/4. With feedback, the unique best first step is sensor 0. Reading 1 redirects the next purchase to sensor 2. Reading 0 would select sensor 1. Together these choices achieve zero loss. An adaptive first choice can lie outside the entire optimal fixed set.

## Input contract

- `weights` holds 1 to 256 positive integers for the possible worlds. Each world can include latent offsets, shared errors or other nuisance variables. The weights need not sum to one.
- `readings` has one row per world and 1 to 8 columns, one per setting. Use integer outcomes. Choose bins with a physically justified resolution before fitting.
- `loss` has one row per world and 1 to 8 decision columns. Costs are nonnegative integers. Repeated predicted readings may have different losses. The weights, absolute readings and costs must each be at most one billion.
- `blocks` contains positive integers summing to at most four and no more than the number of settings. Within a block, all settings must be selected before any values are seen. Each setting may be purchased once.
- Optional `observed` supplies one vector per completed batch in the order returned in `next`. Use only observations of the recommended settings. Unknown outcomes, impossible histories and unrecognized fields are rejected.

The exact conditional risk is `numerator/denominator`, kept unreduced to preserve the remaining weight. `taken` lists previous setting batches. `next` is the next batch or an empty list when finished. `decision` gives the terminal decision index or null if more observations are pending. `worlds` includes every compatible scenario. Ties use the lexicographically first sorted batch and then the lowest decision ID. Use `from rockyscience.planner import plan` for the same JSON-compatible interface in Python.

## Scope and reproduction

Risk is the expected loss under the supplied discrete model. The algorithm minimizes the sum of weighted losses over all branches of each candidate batch, with memoization by surviving rows, unused settings and depth. It assumes known measurement and loss tables with no additional cost for receiving feedback. The [Lean proof](experiments/lean_timing/README.md) establishes why a finer schedule can emulate a coarser one. It also demonstrates that moving a single feedback point can hurt. The [resonator enumeration](experiments/feedback/README.md) and [force-field simulation](experiments/chem_timing/README.md) use their own solvers because their observation and loss models differ.

From the project root, run `python3 -ISB experiments/replay.py`. Add `--lean /path/to/lean` to also check the formal argument using an existing Lean 4.32.0 executable. This command verifies the included timing studies and reconstructs the [Web evidence counts](experiments/web/README.md) and aggregate workflow tables. It runs sequentially. Model weights, closed evaluation records and private grading data are excluded.
