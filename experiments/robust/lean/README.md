# A sharp error certificate for adaptive measurements

An adaptive policy estimates a nonnegative integer target to absolute error
at most r **if and only if** every possible transcript leaves a target span
of at most 2r. Here the guarantee is uniform over all compatible worlds and
errors. The result assumes a complete finite list of compatible worlds per
transcript, which may account for joint noise and nuisance parameters.

## Reproduce offline

Use an existing Lean 4.32.0 executable. Set `LEAN` to its path and run from
this directory.

```sh
"$LEAN" -j1 Robust.lean
python3 -ISB check.py "$LEAN"
```

[Robust.lean](Robust.lean) imports only `Init`. All 21 dependency reports
should say `does not depend on any axioms`. The optional second command
checks the version and every report, then independently searches the small
circuit using the Python standard library. Neither command needs a package
manager or network connection.

## What the proof gives a planner

A deterministic policy chooses the next query from earlier replies.
A transcript records each query and its answer. The estimator is an
integer-valued function of that transcript. Queries can be repeated.
The theorem also applies to restricted policies by considering only trees
satisfying the restriction.

* `sharp` characterizes exactly when a fixed policy admits such an estimator.
  Two compatible targets must both lie within r of the same output. Conversely,
  take the largest lower endpoint max(0, target − r) over all compatible worlds,
  using zero for an empty list. The span bound puts this output within r of
  every compatible target. For an individual nonempty transcript the optimal
  radius is the half-span rounded up.
* `obstruction` supplies a lower bound against **all** adaptive trees with a
  given number of queries. Prescribe one reply for each query. If every query
  list of the budgeted length leaves some pair more than 2r apart under those
  replies, every adaptive policy fails. The pair may depend on the list.
  Feeding the replies through the actual policy constructs the list it buys.
  Only that transcript needs to be jointly possible for the pair.
* `shared` and `unavoidable` give a simpler test when any sequence of
  individually permitted errors is allowed. A fixed pair sharing a possible
  answer to each query has a common transcript under every policy. For
  correlated errors the full joint compatibility test is essential.

The public `rockyscience/planner.py` chooses batches by weighted expected
loss on a finite world table. This proof concerns worst-case error. Its
compatibility relation can use the same table, ignoring weights and retaining
all matching rows. A batch may be a single query with a vector reply.
The companion `experiments/lean_timing/Timing.lean` proves preservation of
transcripts under schedule refinement. Here equal transcripts identify which
target values a uniform certificate must cover. Neither proof verifies a
particular planner implementation.

## A quantized circuit

Two ideal series resistors independently take integer values from 3 through
8 ohms. Estimate their sum in integer ohms. A probe measures the voltage
drop across either resistor at current 1 or 6 mA. With resistance R in ohms,
the nominal voltage in mV is IR. Add any integer error from −1 through 1 mV
and report the nonnegative ADC code obtained by floor division by 4 mV.
The largest possible raw value is 49. `exact_adc` checks the raw-error and
bin-intersection descriptions agree over the entire finite domain.

| Available currents | Probe budget | Exact minimum worst-case error |
|---|---:|---:|
| 1 mA | Any finite number | 5 Ω |
| 1 or 6 mA | 1 | 3 Ω |
| 1 or 6 mA | 2 | 0 Ω |

At unit current the ideal unquantized map measuring both components is
the identity in these units. Its Jacobian has full rank. Yet the devices
(3,3) and (8,8) can both report code 1 on every probe, via raw voltages
4 and 7 mV. Their totals are 6 and 16 Ω. Constant output 11 attains the
sharp bound of 5.

At 6 mA, code y uniquely recovers the queried resistance as
floor((4y+5)/6). Any pair with different totals admits a separating probe
(`pair_separable`). Still, whichever single site is measured, the other
may be 3 or 8 Ω. Reporting its contribution as 5 Ω yields worst-case
error 3, and error 2 is impossible. Measuring both sites at 6 mA is exact.
The Lean threshold theorems cover the table. The independent Python search
checks unit-current budgets 0 through 4 and both-current budgets 0 through 2.

This is an idealized example. It assumes exact currents and fixed resistance,
and ignores heating and saturation. It provides no noise calibration or
performance estimate for any empirical instrument.
