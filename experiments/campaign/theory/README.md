# Correcting a substitution with one opportunity for feedback

Consider a finite catalog of possible specimens. Each has an ideal code for every channel. Read a fixed first batch, observe its reply, then choose a fixed second batch. No channel can repeat within or across batches. Up to one arbitrary code substitution may occur anywhere. The experiment must recover the specimen for every allowed reply, including an entirely clean one.

**Theorem.** For a particular first reply, keep each specimen whose predicted first string differs from that reply at most once. Its remaining budget is one minus that distance. A decoder for the chosen second batch exists exactly when every pair of distinct survivors has a Hamming distance on that batch strictly greater than the sum of their remaining budgets.

| Status of the two specimens after the first reply | Minimum distance on the second batch |
|---|---:|
| Both still clean | 3 |
| Only one still clean | 2 |
| Both have spent the substitution | 1 |

For a policy to work on every first reply, the test must hold for every reply on its own chosen second batch. Empty survivor sets impose no condition. Without a first batch, all specimens start clean and the fixed panel needs minimum distance three.

## What Lean verifies

[Channel.lean](Channel.lean) imports only Lean's `Init`. The channel, code and model types have decidable equality. The model catalog is a finite list, and the code alphabet can have any size. A fixed table assigns a code to each model and channel. A decoder receives two ordered lists of measured channel and code pairs. Its inputs omit unmeasured coordinates. The policy can use only the captured first record to select the next panel.

1. `Channel.overlap` proves that two response balls intersect exactly when the distance between the centers is at most the sum of their radii. The backward direction builds a common reply coordinate by coordinate. A new coordinate never overwrites an earlier reading.
2. `Channel.necessary` uses any overlap to force conflicting decoder outputs. `Channel.sufficient` constructs a decoder by selecting the first compatible catalog entry and proves that it returns the true specimen.
3. `Channel.block_iff` gives the equivalence after a particular first reply for any natural error budget. `Channel.policy_iff` proves that one common decoder works across all first replies exactly when the condition holds in every branch.
4. `Channel.one_error` specializes to one arbitrary substitution. `Channel.fixed_panel` proves the fixed-panel distance-three criterion directly, including necessity.

These are finite-catalog coding statements. They do not certify any particular physical simulator, floating-point intensity, digitization margin, search count or model submission. The separate program enumerating scan choices must check the criterion on its actual code table.

## Local verification

Run the following command with Python 3 and an installed Lean 4.32.0 executable.

```sh
python3 -ISB check.py /absolute/path/to/lean
```

[check.py](check.py) checks all 16 theorem dependency reports and fails on any unexpected compiler output. The local run with Lean 4.32.0, commit `8c9756b28d64dab099da31a4c09229a9e6a2ef35`, reported no axiom dependencies for any of the 16 theorems. The checker also directly enumerates 30,888 ordered pairs of ideal strings and residual budgets over binary and ternary alphabets for lengths zero through four. This finite calculation checks the three distance thresholds independently. No package installation or network access is needed.
