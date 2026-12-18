# Can six ultrasonic fans resolve a plate?

Every six-scan design gives 48 readings for 32 stiffnesses and 12 unknown clock terms. A count of equations alone conceals a geometric obstruction. **At least 716,712 of the 906,192 possible designs (79.09%) cannot have full column rank on any plate in this model.** Even when a design has full rank on a uniform plate, small timing errors can swamp the stiffness estimates.

This post-hoc calculation uses the public geometry and a uniform synthetic plate. It uses no calibration measurements, hidden specimen, model transcripts or agent scores. [Plan.md](Plan.md) documents the sampling rule fixed after an exploratory study and before this separate sample was evaluated.

## Reproduce

Run in this folder with Python 3.10 or newer. Both commands use only the standard library and one process. The first prints the [stored results](results.json). The second checks those results by recomputing them and independently verifies the geometric counts, sample, ranks and noise classifications.

```sh
python3 -ISB study.py
python3 -ISB verify.py
```

## A plate-independent obstruction

There are 32 scan IDs. A design selects six without replacement. Each fan has eight rays and its own two clock terms. At most six independent readings per scan survive clock adjustment, so five fans can never resolve all 32 stiffness parameters. The six-fan design space has C(32,6) members. Every member appears once in the geometric count.

| Mutually exclusive condition | Six-scan designs |
|---|---:|
| At least one cell receives no positive-length ray segment | 391,352 |
| Every cell is hit, but some cell receives only one ray | 325,360 |
| Every cell receives at least two rays | 189,480 |

A cell has two independent unknown stiffnesses. Only rays traversing its interior can constrain them. With no ray both Jacobian columns vanish. With a single ray they can have nonzero entries only in the same row and span at most one dimension. Removing clock terms cannot increase that dimension. These failures hold regardless of the stiffness values. If two or more rays through one cell have only one common mode and squared direction, their derivatives are proportional to their segment lengths. This additional test eliminated no further designs here.

Both scripts use rational geometry. The first clips each ray to each cell. The other splits the ray at grid lines, assigns each open segment by its midpoint, and packs the hit counts into 16 six-bit integers. Counts cannot overflow because each cell sees at most 48 rays. Both methods agree on all 256 path decompositions and the complete three-way census.

## Numerical study at the nominal plate

We sampled 2,048 distinct panels uniformly without replacement using the deterministic SHA-256 integer selection in [Plan.md](Plan.md). We used a raw timing noise standard deviation of 10⁻⁸ and required each stiffness standard error to be at most 0.004.

| Nominal result | Sampled designs | Share of sample |
|---|---:|---:|
| Numerically deficient rank | 1,809 | 88.33% |
| Rank 32 after clock removal, peak standard error above 0.004 | 226 | 11.04% |
| Rank 32 after clock removal, peak standard error at most 0.004 | 13 | 0.63% |

Among 239 full-rank cases the median peak standard error was 0.01557. The 10th and 90th percentiles were 0.00525 and 0.14851. The scripts use the nearest-rank convention, selecting the item at one-based index ceil(q n). The nearest passing and failing cases had peak standard errors of 0.003966 and 0.004257. The 13 passing panels describe this sample at the nominal plate. Their frequency is neither a count over all designs nor a claim that an unknown plate will be recovered.

## Geometry and propagation law

The unit square is divided into sixteen equal cells in four rows from the bottom and four columns from the left. For scan d from 0 to 31, set e = floor(d/4) mod 4 and a = (2 + 4(d mod 4))/16. Receiver j from 0 through 7 has coordinate b = (4.5+j)/16.

| e | Source | Receiver |
|---:|---|---|
| 0 | (0,a) | (1,b) |
| 1 | (a,0) | (b,1) |
| 2 | (1,a) | (0,b) |
| 3 | (a,1) | (b,0) |

For ray direction (p,q) of unit length, the two squared phase speeds are the eigenvalues of the following cell matrix.

```text
[ xx p² + q²      2.12 p q   ]
[ 2.12 p q        p² + yy q² ]
```

Use the larger eigenvalue for d below 16 and the smaller one otherwise. A segment of length L contributes L/√λ to the phase time. The model prescribes straight paths and omits refraction and mode conversion. Each reading also includes an unknown scan-specific offset and a slope times (j−3.5). All derivatives are evaluated with xx = 4 and yy = 3.7 in every cell. The 32 local stiffnesses remain independent parameters in the sensitivity calculation.

## Noise and cross-checks

Let J contain timing derivatives with respect to all 32 stiffnesses. Let P remove the constant and linear clock terms separately from each eight-receiver fan by orthogonal projection. For independent raw timing noise with variance σ², eliminating the clock columns in the full information matrix gives the linearized stiffness covariance σ² (Jᵀ P J)⁻¹ whenever it exists. The reported peak is the largest square root of a diagonal entry. A small value quantifies local noise sensitivity under the assumed model. It does not establish uniqueness for the nonlinear inverse problem.

The primary calculation differentiates the eigenvalue characteristic polynomial and applies column-pivoted Householder QR directly to the projected derivatives. A pivot is retained if its square exceeds the larger of 10⁻¹⁸ and 10⁻¹² times the largest initial squared column norm. This numerical convention is separate from the exact geometric impossibility result.

The second calculation differentiates the explicit two-eigenvalue formula. It forms six orthonormal clock-free contrasts using discrete polynomials of degree two through seven on the eight receivers, then uses diagonal Schur elimination and block inversion. The methods agreed on all 2,048 ranks and cap classifications. The maximum relative difference in the peak noise gain among full-rank cases was below 0.000015 in the audit run. The verifier rejects disagreement in any rank or classification and checks that the relative difference stays below 0.001. The stored sample digest hashes eight bytes per draw in order, consisting of the six ascending scan IDs, numerical rank, and 0 or 1 for satisfying both rank and precision.
