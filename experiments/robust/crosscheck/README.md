# An independent check of the seven-lag spectral bounds

Observe seven distinct cosine moments, chosen from lags 1 through 12, of a probability measure on θ ∈ [0, π]. Let W denote the range width of the mean of

```text
f(x) = 1444 / (10000 x² − 4600 x + 1973),   x = cos θ,
```

over all probability measures matching the chosen readings. Atoms are allowed. We compare worst-case W on transcripts with |yₖ| ≤ 1/40 at each **measured** lag. The ambiguity set has no bound on omitted moments other than what follows from being a probability measure.

This checker reproduces the classification and minimax bounds from the [aperture experiment](../aperture/README.md) with different polynomial, linear algebra and ambiguity certificates. It reads the public [certificate](../aperture/certificate.json) and imports no code from that experiment. All numerical checks use integers and rational arithmetic.

## Reproduce

Use Python 3.9 or later. From this directory run `python3 -ISB check.py | cmp - results.json`. A standalone copy needs only `check.py` and the public certificate. In that case run `python3 -ISB check.py /path/to/certificate.json`. The [output](results.json) gives outward-rounded bounds in units of 10⁻¹⁰, positive lower bounds on the smallest recovered atom mass, and Sturm sign variation counts at −1 and 1. Panel labels identify the extra lag beyond {1,2,3,4,5,7}.

## Six panels with tight guarantees

For each candidate panel the certificate provides two Chebyshev polynomials q in the measured basis. The checker evaluates each signed residual ±[(10000 x² − 4600 x + 1973) q(x) − 1444] at d+1 distinct integers, where d is the largest lag plus two. Each Chebyshev value comes from the binomial expansion of the real part of (cos θ + i sin θ)ᵏ, continued as a polynomial in x. Forward differences determine the whole residual exactly. The residual is strictly positive at both endpoints. Its Sturm sequence has equal variation counts there, proving the absence of roots between them. The lower and upper polynomials therefore sandwich f. The largest difference in their expectations over the 128 vertices bounds W throughout the box by linearity.

One common vector of 12 correlations suffices for a lower bound on every policy. Its realization has density 1 + 2 Σ yₖ cos(kθ) relative to dθ/π, positive by the verified inequality 2 Σ |yₖ| < 1. On each candidate panel two sets of eight support points are provided. The checker obtains both sets of weights by Cramer's rule with fraction-free determinant evaluation, verifies positivity, normalization and measured moments, then subtracts the two filter means. The spectra witnessing that gap may depend on the final panel. They agree on the entire observed path leading to it.

The checker repeats this construction after rounding the common vector to multiples of 10⁻⁶. All supports remain feasible and the same rounded **minimum** lower bound survives. The two vectors need not be outputs of any specific random generator.

## An independent obstruction for 786 panels

The following construction permits atoms. The [continuous-density proof](../spectrum/README.md) gives a different obstruction.

For measured set A, use the same continuous part in each of two spectra, with density

```text
1 − c + 2 Σ_{k∈A} yₖ cos(kθ),    c = 16/25.
```

It has mass 1 − c and density at least 1 − c − 14/40 = 0.01. Add mass c on each of the following two grids, folding phases by θ = arccos(Re u). This folding preserves all cosine moments.

* If m ∈ {1,2,3,4,5} is missing, use the 18 roots of u¹⁸ = 1 with probabilities (1 ± cos(mθ))/18. The two signs give two normalized nonnegative measures. Every measured moment of both grids vanishes because an average of uʲ vanishes for 0 < |j| < 18 and 12 + m < 18.
* If lag 7 is missing, use the uniform distribution on the seven roots of u⁷ = 1 for one spectrum and u⁷ = −1 for the other. The only multiple of 7 among the available lags is missing.

To evaluate the filter exactly on a uniform grid uⁿ = s with s = ±1, set gₖ = mean[uᵏ f(Re u)]. Conjugation symmetry makes gₖ real. Multiplying by the filter denominator gives

```text
2500(gₖ₋₂ + gₖ₊₂) − 2300(gₖ₋₁ + gₖ₊₁) + 6973 gₖ = 1444 [k = 0]
for k = 0,...,n−1,    with gₖ₊ₙ = s gₖ.
```

These rational systems have nonzero determinants. The first construction gives gap 2c |gₘ|. The second gives c times the absolute difference between the two values of g₀. The smallest certified gap across the six missing-lag cases is at least **0.0616825623**. Thus every omitted case exceeds 0.060 for every allowed measured vector.

## Scope of the conclusion

Exactly six of the 792 panels guarantee W below 0.060. The unique best deterministic fixed panel adds lag 9. Its uniform upper bound is **0.0434431232**, while the common vector forces W at least **0.0434430431** for every final panel. An adaptive policy sees that vector one observation at a time. Since the lower bound holds for every choice of final panel on this same input, it also bounds the expectation over any internal randomization. Adaptive selection can reduce the worst-case width by at most **8.01 × 10⁻⁸**. This leaves open smaller improvements and gains on individual spectra.
