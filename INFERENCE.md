# Survey covariance and bounds from incomplete evidence

From the repository root, run the example below in a POSIX shell using Python 3.10 or later. For interactive use, start the terminal and enter the two `probe` lines at the home prompt. Both are public `scholar` operations.

```sh
python3 -B -m rockyscience tui <<'END'
probe scholar {"op":"fay_brr_covariance","rho":0.5,"components":[{"estimate":10,"replicates":{"a":9,"b":11,"c":9,"d":11}},{"estimate":5,"replicates":{"d":4,"b":5,"a":6,"c":7}}]}
probe scholar {"op":"partial_identification","payoff":[0,1,0],"moments":[{"values":[0,0,1],"lower":0.25,"upper":0.25},{"values":[0,1,1],"lower":0.4,"upper":0.65}]}
quit
END
```

From Python, put either JSON object in `request` and call the built-in registry.

```python
from rockyscience import InstrumentRegistry

registry = InstrumentRegistry(include_user=False)
request = {"op": "partial_identification", "payoff": [-1, 2], "moments": []}
result = registry.probe("scholar", request)
assert (result["lower"], result["upper"]) == (-1, 2)
```

These calculations take only the numbers in the request, ignore session history, and run offline without external model calls or observation charges. The examples use synthetic aggregates.

## Fay balanced repeated replication

Suppose a survey provides two estimates from the full sample and four recomputations with replicate weights. Component order fixes matrix order. Replicate IDs, rather than column positions, identify a common perturbation across all components. In the first example the vectors of deviations from the full estimates, in ID order a through d, are `[-1, 1, -1, 1]` and `[1, 0, 2, -1]`. Their inner product is −4.

For R equally scaled replicates and Fay factor ρ, use

```text
d_r = estimate from replicate r − full-sample estimate
V = sum_r d_r d_rᵀ / (R (1 − ρ)²)
```

Here R = 4 and ρ = 0.5, so the denominator is one. The result is `covariance = [[4,-4],[-4,6]]`, with standard errors 2 and √6. The second component shows why centering on the mean of the replicates would give a different answer. `covariance_exact` retains rational entries, including off-diagonal signs.

Use 1–16 components. Each requires `estimate` and a map of 2–256 `replicates` under the same IDs. IDs contain 1–48 ASCII letters, digits, dots, underscores or hyphens. Use 0 ≤ ρ < 1. The convention uses replicate multipliers ρ and 2−ρ. Ordinary BRR uses ρ = 0. Recompute the full estimand under each supplied set of replicate weights, including any ratios, eligibility restrictions and wave contrasts, before calling this operation. It cannot infer the survey design, check that weights were correctly constructed, or infer missing replicates. Singular matrices are valid. No inverse or Wald test is implied.

## Partial identification with finite support

The second example assumes a binary outcome that cannot decrease under treatment. The three possible pairs of untreated and treated outcomes are (0,0), (0,1) and (1,1). The payoff is the difference within each pair. Suppose the untreated mean is exactly 0.25 and the treated mean lies between 0.4 and 0.65. Under these population restrictions the average effect is between 0.15 and 0.4. The mixtures `[3/5, 3/20, 1/4]` and `[7/20, 2/5, 1/4]` attain the endpoints. These are identification bounds. Sampling uncertainty and identification assumptions require separate justification.

Specify 1–16 latent types via `payoff` and 0–24 `moments`. Each moment supplies one `values` vector in the same type order and inclusive `lower` and `upper` bounds for its population mean. Equal endpoints impose an equality. An empty list imposes only the probability simplex. No smoothness or monotonicity is added by the tool. Encode substantive assumptions in the support and rows. This small finite mixture model does not reconstruct a larger clustered study, select audits or infer inaccessible measurements.

For weights x ≥ 0, write the constraints as A x ≤ b in the following order.

1. The all-ones row with right side 1 and its negative with right side −1 enforce unit mass.
2. For each moment in input order, add its values with the upper endpoint. Then add the negated values with the negated lower endpoint.

An exact two-phase simplex uses a common relaxation for feasibility and Bland's rule for tie breaking. Each endpoint has a limit of 512 pivots across both phases. Infeasibility or exhaustion returns an error without an interval. Each certificate gives `value`, `mixture` x and `dual` y as rational strings. To check it, let c be the payoff for the upper endpoint or its negative for the lower endpoint. Verify x ≥ 0, A x ≤ b, y ≥ 0, Aᵀ y ≥ c and cᵀ x = bᵀ y. For the lower endpoint negate this common value. The instrument independently checks both certificates against the original rows before returning. Use the rational strings for comparisons at tight thresholds. The top-level decimal fields are convenient approximations.

## Input limits and independent tests

Use finite JSON numbers, with nonzero absolute values from 10⁻¹² through 10¹². Rescale inputs before analysis if needed. Booleans, numeric strings, extra fields, duplicate JSON keys in the terminal and nonfinite values are rejected. The terminal limits each command to 65,536 characters including its line ending. For larger requests within the dimensional limits, use the Python interface. Rational operations use the shortest round-trip decimal spelling of each parsed number. JSON parsing can round a literal before the computation starts. The exact certificates apply to the parsed data.

```sh
python3 -B -m unittest discover -s tests -p test_inference.py
```

The tests check the two analytic examples, shuffled replicate IDs, singular covariance, malformed inputs, signed payoffs, repeated constraints and infeasible mixtures. A separate geometric calculation eliminates one of three weights and enumerates all line intersections for 96 seeded test problems. It checks both extrema and the returned witnesses.
