# When does earlier feedback help?

**Splitting a batch preserves every attainable transcript. Moving a single feedback opportunity can help or hurt.** This directory contains a self-contained Lean 4.32.0 proof and two finite examples. The examples establish the lack of a universal ordering between schedules 1+2 and 2+1.

## Reproduce offline

Use an existing Lean 4.32.0 toolchain. Set `LEAN` to the path of its executable. The proof imports only `Init`. It needs no project, package manager or network access.

```sh
"$LEAN" -j1 Timing.lean
python3 -ISB check.py "$LEAN"
```

The first command checks [Timing.lean](Timing.lean) directly. It prints 15 dependency reports. Every report should say `does not depend on any axioms`. The second command uses Python 3.10 or newer and only its standard library. It checks the Lean version and reports, reads the two tables from the source and independently enumerates all ordered experimental designs in each example.

```text
Lean 4.32.0 15 checked declarations with no axiom dependencies
earlyTable 3 6 4 6
lateTable 4 4 6 6
```

## The experiment

A hidden state fixes a reading for every action. A policy chooses an entire ordered list of settings before seeing any readings in that batch. Its continuation can use those readings to choose later settings. A legal policy never repeats a setting along a realized path. The transcript is the ordered sequence of setting and reading pairs, with the batch boundaries removed.

A state is identified if no other state in the supplied list has the same transcript. Use a complete list without duplicates to count distinct states. An ambiguous group contributes zero. For risk, a decoder maps a transcript to a decision and the evaluator sums a natural-number loss over the list. Integer state weights can be included in the loss. A common positive normalization preserves the ordering.

## What Lean proves

| Result | Meaning |
|---|---|
| `budget`, `usesBudget` | Splitting a batch keeps the total number of settings. Every policy uses exactly its scheduled number on every state. |
| `embed`, `sameTrace` | Keep the old list, execute its prefix and execute the original suffix regardless of the intermediate observation. Concatenate both sets of readings before invoking the old continuation. The transcript agrees pointwise for every response function. |
| `preserve`, `sameDecision` | The original restriction on repeated settings and the output of any fixed decoder are preserved. |
| `sameCount`, `sameRisk` | The embedded policy has exactly the original singleton count and loss. |
| `count_nondec`, `risk_nonincrease` | For attained optima, the best singleton count cannot decrease and minimum risk cannot increase. |
| `Examples.incomparable`, `Examples.bothSequential` | Both strict comparisons in the examples hold against arbitrary competing policies. A fully sequential policy resolves all six states on both tables. |

The refinement relation permits a split after any prefix, with any suffix, and any number of successive splits. For budget three, both 1+2 and 2+1 refine 3. Both can be refined into 1+1+1. Moving a boundary from 1+2 to 2+1 removes one decision opportunity and introduces another.

The optimality statements take a witness attaining the optimum and a bound against all legal policies. The pointwise embedding requires neither witness. These statements assume a fixed deterministic observation law and no extra cost or change of state due to returning a batch. They provide no guarantee that an approximate solver will find an optimal policy.

## Two exact witnesses

Each state is equally weighted. A five-bit row gives the response to sensors 0 through 4 from left to right. Each run uses three distinct sensors.

| State | earlyTable | lateTable |
|---|---|---|
| 0 | 00000 | 00000 |
| 1 | 00100 | 10000 |
| 2 | 00110 | 01001 |
| 3 | 00101 | 00100 |
| 4 | 01101 | 10011 |
| 5 | 11101 | 01010 |

| Identified states out of six | Fixed 3 | Early 1+2 | Late 2+1 | Sequential 1+1+1 |
|---|---:|---:|---:|---:|
| earlyTable | 3 | 6 | 4 | 6 |
| lateTable | 4 | 4 | 6 | 6 |

On the first table, measure sensor 4. A zero selects sensors 2 and 3. A one selects 0 and 1. For any pair chosen before its readings, Lean proves the existence of a joint reading for which every possible last sensor leaves at least two states tied. The upper bound of four is attainable.

On the second table, start with sensors 0 and 1. Choose 2 on reading 00 and 3 otherwise. For any first sensor alone, the zero branch leaves a pair tied for every choice of two further sensors. The proof applies the obstruction to the actual continuation on that branch. The finite branch checks use kernel reduction. They include repeated settings for the upper bounds, while every attaining witness uses distinct settings.

The Python cross-check enumerates 60 fixed, 720 early, 1,620 late and 6,480 sequential ordered plans per table, including assignments on unreachable branches. Lean certifies the early, late and sequential entries. The fixed column comes from Python. These small constructions are separate from any physical array or model trial. Their proofs do not certify the numerical values of a larger enumeration.

Released under the [MIT license](LICENSE).
