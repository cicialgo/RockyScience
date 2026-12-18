# What can two readings identify?

In this synthetic array six distinct resonator cartridges can occupy six mounts. Without added loads, every mount is equivalent. Exchanging two whole cartridges leaves the base response invariant at every frequency. A load attached to a mount breaks this symmetry. The first reading can then guide the next choice.

## Reproduce the design calculation

From the repository root, run the following with Python 3.10 or later.

```sh
python3 -ISB examples/05_two_readings.py
python3 -ISB experiments/rig/rig_audit.py
```

The [plan](Physics-Plan.md) fixes the parameters, profiles, resolution, objective and tie-breaking rules. The [complete results](results.csv) include all widths. The terminal uses the primary width 0.002. The numbers below count uniquely identified layouts out of 720.

| Width | Best single reading | Two bare readings | Best fixed pair | Best adaptive policy |
|---|---:|---:|---:|---:|
| 0.0005 | 149 | 0 | 716 | 720 |
| 0.002 | 9 | 0 | 396 | 579 |
| 0.005 | 2 | 0 | 116 | 167 |

At width 0.002, adapting the second setting gains 25.42 percentage points. The selected adaptive policy identifies 254 layouts missed by the fixed pair and misses 71 that the fixed pair resolves. Optimizing only the first measurement, then choosing the second as well as possible, identifies 503. At the finest width there is little room for improvement.

## Physics and decision rule

For a cosine drive of amplitude F and angular frequency w, write z = k + i c w for each branch and b = (m + added mass) w². The base displacement has complex amplitude

```text
X = F / (1.25 - 1.5 w² + i 0.18 w - sum(z b / (z - b))).
```

Each reading is the pair of integer bins obtained by rounding the real and imaginary parts of X divided by the width. After each reading keep exactly the orders with matching bins. Count a layout as identified only if its final cell contains one order. The uniform prior assigns each of the 720 orders equal weight. There is no additional measurement noise.

The fixed design enumerates all 105 unordered pairs of distinct settings. For each proposed first setting the adaptive policy partitions orders by their first reading. It selects a second setting separately for each cell to maximize the number of singleton outcomes. It then maximizes the sum over those cells to choose the first setting. Ties minimize the expected size of the remaining set, then use setting order. The example in `lab rig` has a fixed public layout and illustrates one path. The policy uses the current reading and public parameters only.

The first script compares elimination of branch coordinates to the full complex solve, then verifies the counts with a second implementation. The independent audit reconstructs the equations with integer arithmetic and compares all 32,400 complex bin pairs. It also tests the interactive planner at each reachable first reading for the primary width. Counts are exact for this finite experiment. They measure identification under this observation model. They do not measure the accuracy of a coding agent, the probability of guessing correctly in an ambiguous cell or performance on a physical rig.

## Separate nonlinear prediction

After identification, the terminal uses the six-cartridge hypothesis to simulate a new load at w = 1.11 with a cubic spring coefficient of 0.35. The C99 RK4 integrator starts from rest. It computes the fundamental base amplitude and mean dissipation. For a periodic trajectory the mean drive power is −F w Im(X)/2. The public check compares both powers and the response at 160 and 320 steps per cycle. The lab allows up to 720 cycles for transients to decay. The existing batch mode retains its original 90-cycle limit.

```sh
python3 -ISB experiments/rig/nonlinear_spot.py
python3 -ISB experiments/rig/settling.py
```

These checks additionally need a local C99 compiler. The first independently integrates the example in relative coordinates with a fifth-order method and a full-state stopping condition. The second emits one diagnostic CSV row per layout.

For the paper's example, find `index=314` in that output. The [archived batch calculation](../../rockyscience/packs/physics_sim/instrument.py) (`duffing_rk4`) gives `previous_gap` ≈ 5.66 × 10⁻⁶, above the teaching lab's power-balance tolerance. The [lab calculation](../../rockyscience/rig_lab.py) (`rig_settle`) gives `long_gap` ≈ 4.37 × 10⁻¹¹ and `refinement_delta` ≈ 7.51 × 10⁻⁹. To reproduce the paper's power check, use [the lab session](../../examples/rig_session.py).

The two gap columns compare different cycle limits and time steps. The refinement column compares 160 and 320 steps per cycle with the longer limit. The integration comparison was added after observing a residual on the example. It does not affect the design results or change the archived batch calculation. Agreement on a zero-start trajectory does not establish a unique attractor.
