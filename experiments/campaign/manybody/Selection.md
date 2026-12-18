# A scan can identify the model and still make error correction impossible

A technician preparing six spectral measurements can test a proposed setting before using it. The synthetic ring has 32 possible states and 25 measurement settings. The design must recover any state after one arbitrary code substitution. It must work for the **six settings actually chosen**. A procedure that changes its future queries in response to a corrupted reading is a different experimental design.

## Try a choice at the terminal

From the package root, run `python3 -SB -m rockyscience tui`. Start with channels (2,2) and (2,3), with momentum first and frequency bin second. Compare two third scans.

```text
design PQ05 {"prefix":[{"q":2,"band":2},{"q":2,"band":3},{"q":4,"band":1}]}
design PQ05 {"prefix":[{"q":2,"band":2},{"q":2,"band":3},{"q":1,"band":3}]}
```

| Third scan | Distinct ideal strings | Minimum Hamming distance | Qualifying completions out of 1,540 |
|---|---:|---:|---:|
| (4,1) | 32 | 1 | 0 |
| (1,3) | 31 | 0 | 1 |

The first option identifies every state in a noiseless experiment. Its lead disappears under the stated error model. Even after three more observations, at least one pair will differ in fewer than three positions. The second option leaves a pair tied but permits a design that can correct an error. See [a second example](../../../PREFIX.md) where both choices give exactly the same immediate diagnostic.

## Recompute from the public Hamiltonian

Run `python3 -ISB selection.py` here. The script recomputes the [published counts](selection.json) and invokes an [independent real-matrix calculation](independent.py). Neither requires a specimen. The numerical check against the complex-sector calculation is described in the [spectroscopy guide](README.md). The detector resolution, 32 candidate Hamiltonians and error model are fixed.

Two words admit error correction exactly when their Hamming distance is at least three. A six-setting panel therefore fails if two models coincide on some four of its columns. We tested all 177,100 unordered panels. The 15 valid panels contain 1, 14, 63, 130, 137, 72 and 15 distinct subsets of size zero through six, respectively. A prefix is viable exactly when its unordered settings are a subset of a valid panel. Each valid panel contributes one appearance to the empty prefix and six appearances to the singleton count with multiplicity.

## Compare selection rules

Every step chooses an unused setting. Ties are broken uniformly at each step. No realized observation is used to break a tie. Probability mass follows every tied choice, including those with zero valid completions. Once a prefix has no valid completion, adding any later settings cannot restore feasibility. We use exact rational arithmetic for this recursion. The denominator of the final probability is not a number of experimental trials.

| Rule | Probability of a valid six-setting panel |
|---|---:|
| Uniform choice | 3/35,420 |
| Maximize the number of distinct ideal strings | 3/1,309 |
| Maximize entropy under the uniform prior | 3/1,309 |
| Maximize minimum distance, then the number of distinct strings | 22,071,493/179,699,520 |
| Minimize the number of pairs at distance zero, then one, then two and so on | 1 |

For the entropy criterion, minimizing the product of each bin size raised to its own size avoids floating-point tie errors. The last rule succeeds from the empty set in this family. We also tested it from every viable three-setting prefix and found four where even its best choice destroys feasibility. None is reached by the rule when started from scratch. These comparisons are exploratory. They concern this finite instrument and give no guarantee for a new Hamiltonian or detector.

The terminal's completion count and policy calculations were introduced after the four physics pilots. The agents could inspect current separation in the instrumented arm. They were never given the number of valid completions. The rules in this table are independent design heuristics and do not describe the agents' internal reasoning.
