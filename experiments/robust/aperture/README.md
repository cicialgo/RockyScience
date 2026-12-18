# How much can feedback narrow worst-case spectral uncertainty?

A measurement reports the exact mean of cos(kθ) for a stationary ensemble on [0,π]. Choose seven distinct lags from 1 through 12, possibly using past replies. The target is the mean of the filter

    f(x) = 0.38² / ((x − 0.23)² + 0.38²),    x = cos θ.

Given a transcript, define its width W as the supremum minus the infimum of this mean among **all probability measures matching the measured moments**. The following design comparison evaluates the worst W on transcripts whose measured moments have magnitudes at most 1/40. It imposes no prior bound on unobserved moments when inferring W. These are ideal exact measurements. A finite sampling error model would require new bounds.

**Exactly six of 792 unordered panels guarantee W ≤ 0.060 on that class.** They contain 1, 2, 3, 4, 5 and 7, plus one extra lag. Among fixed panels the unique minimax one has extra lag 9. Adaptive choice can reduce its worst-case width by **less than 0.000000081**, even with noiseless feedback. This bound does not rule out an improvement on an individual sample.

| Extra lag | Lower bound from a common transcript | Uniform upper bound |
|---:|---:|---:|
| 6 | 0.0482962946 | 0.0500486164 |
| 8 | 0.0450673344 | 0.0490288183 |
| 9 | 0.0434430431 | 0.0434431232 |
| 10 | 0.0482884469 | 0.0510161157 |
| 11 | 0.0509717254 | 0.0542641580 |
| 12 | 0.0526533575 | 0.0553490355 |

## Proof and verification

1. [Necessary lags](../spectrum/README.md) gives two strictly positive phase densities for each transcript from any of the other 786 panels. They agree on all measured moments, yet their means differ by more than 0.060.
2. Each remaining panel has two polynomials q−, q+ in its measured Chebyshev basis, including the constant. Write D for the filter denominator. The verifier multiplies by D and converts the two signed differences to Bernstein form on [−1,1]. It checks nonnegative coefficients on a dyadic subdivision covering the entire interval using rational arithmetic. Hence q− ≤ f ≤ q+ pointwise. If d denotes the coefficient vector of q+ − q−, then W ≤ d₀ + Σ |dᵢ|/40, summed over the nonconstant coefficients. This bound holds for every allowed transcript. It concerns the width itself. A particular assessment may additionally require near-extremal feasible spectra.
3. Use the same 12-dimensional vector y in certificate.json for every policy. It is attainable. Relative to dθ/π the density 1 + 2 Σ yₖ cos(kθ) integrates to one, is strictly positive by the triangle inequality and realizes the vector by orthogonality. Follow any deterministic policy by answering its chosen lags with this vector. For each of the six candidate panels the verifier solves two small systems over the rationals to construct nonnegative atomic spectra reproducing precisely the seven measured moments and unit mass. Their filter means differ by at least the listed lower bound. The two spectra give the same answers at every earlier step on this branch, so adapting the next lag cannot distinguish them. All other panels already have the larger lower bound in step 1.
4. Therefore every policy has a transcript of width at least 0.0434430431. The fixed panel ending in 9 guarantees at most 0.0434431232. The gap between these outward-rounded bounds is 8.01 × 10⁻⁸. Each other fixed panel has a strictly larger lower bound. The same common transcript works for any fixed random tape when comparing expected widths over internal panel randomization.

Run `python3 -ISB verify.py` for the table and Bernstein piece counts. Check [the omitted panels](../spectrum/README.md) separately. The two steps together prove the classification. The input is a small public rational certificate, independent of model sessions and study specimens.

## Optional numerical search

Run `python3 -ISB construct.py` to generate candidate coefficients and atom positions from scratch. The floating-point search maximizes the difference of the filter means of two nonnegative measures on a trial grid, imposing equal measured moments and the box bounds. It uses the resulting linear-programming dual to suggest two polynomials. It then moves each constant outward, and searches for small supports at the common vector. Grid resolution affects the suggested certificate. Only the independent rational checks establish the reported inequalities. No result rests on extrapolating a grid test.
