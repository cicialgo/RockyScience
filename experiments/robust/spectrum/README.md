# What can seven exact phase correlations identify?

Consider a stationary ensemble with a probability distribution on phase θ in [0, π]. At each lag k we observe the mean of cos(kθ). A later instrument reports the mean of a Lorentzian filter

```text
x = cos θ
D(x) = (x − 23/100)² + (38/100)²
f(x) = (38/100)² / D(x).
```

**Result.** Choose seven distinct lags A from 1 through 12. Suppose every measured correlation satisfies |yₖ| ≤ 1/40. For **786 of the 792** choices of A, every such vector of readings admits two strictly positive continuous phase densities with exactly those readings and filter means more than 0.060 apart. This gives a necessary condition for narrow inference, even with noiseless measurements. The six other choices remain unclassified by this argument.

The densities below are relative to dθ/π. Equivalently, they are continuous and strictly positive relative to the arcsine measure on x. Their densities relative to ordinary dx can diverge at the endpoints. The construction uses analytic synthetic spectra and no instrument records.

## Reproduce offline

Run `python3 -ISB reproduce.py` in this directory with Python 3.9 or later. The program uses only integers and rational arithmetic, reads no files and emits JSON. To compare the result byte for byte, run `python3 -ISB reproduce.py | cmp - results.json`. The [stored output](results.json) includes two explicit synthetic examples with the same readings within each pair. All displayed decimal intervals round outwards.

## Constructing the two spectra

Set c = 649/1000. A common baseline phase density for the readings is

```text
b(θ) = 1 + 2 Σ_{k∈A} yₖ cos(kθ).
```

Its integral is one, its measured means are yₖ by cosine orthogonality, and b ≥ 1 − 14/40 = 0.65. The following perturbations preserve all these integrals and keep both densities at least 0.001.

* If any harmonic m in {1, 2, 3, 4, 5} is absent, take b(θ) ± c cos(mθ).
* If lag 7 is absent, take b(θ) + c [K(7θ + δ) − 1], with δ = 0 for one spectrum and π for the other. Here K is the order-16 Fejér kernel

```text
K(u) = | Σ_{j=0}^{15} exp(i j u) |² / 16
     = 1 + 2 Σ_{r=1}^{15} (1 − r/16) cos(ru).
```

The squared modulus ensures K ≥ 0. The shifted perturbations use only multiples of 7. The only available lag among these is 7 itself, which is missing. Opposite shifts invert the odd multiples and preserve the even ones. This permits a stronger contrast at lag 7 than a lone cosine of amplitude c.

The pairs depend on the realized readings only through their common baseline. Their filter differences are therefore independent of those readings. An adaptive observer with a fixed random tape would receive identical replies at each step on the two constructed spectra. This statement applies to any completed panel and transcript satisfying the stated size and correlation bounds.

## Exact separation certificates

Write Lⱼ for the integral of f(cos θ) cos(jθ) against dθ/π. The absolute filter difference in the first construction is |2c Lₘ|. The second gives

```text
| 4c Σ_{r=1,3,...,15} (1 − r/16) L_{7r} |.
```

The script bounds these expressions without sampling a frequency grid. Replace f with the polynomial

```text
P(x) = (38/100)² Σ_{j=0}^{119} (1 − D(x))ʲ.
```

The exact remainder is f(x)(1 − D(x))¹²⁰. Since D lies in [0.1444, 1.6573] and 0 ≤ f ≤ 1, each probability mean has error at most (8556/10000)¹²⁰, less than 0.000000007456. Subtracting two means doubles this bound, regardless of the number of harmonics in the densities.

For u = exp(iθ), substituting x = (u + u⁻¹)/2 gives

```text
10000 (1 − D) = 3027 + 2300 (u + u⁻¹) − 2500 (u² + u⁻²).
```

The coefficient of uʲ in the symmetric Laurent expansion of P equals the integral of P(cos θ) cos(jθ) against dθ/π. Starting at zero, the program iterates P ← (38/100)² + (1 − D)P exactly 120 times using this integer stencil with a common scaled denominator. It then deducts twice the uniform error before rounding the gap down.

| Omitted harmonic | Guaranteed difference for the constructed pair |
|---:|---:|
| 1 | ≥ 0.093421195018 |
| 2 | ≥ 0.191383209274 |
| 3 | ≥ 0.099820627568 |
| 4 | ≥ 0.060262539218 |
| 5 | ≥ 0.064367494884 |
| 7 | ≥ 0.061844481729 |

All six omissions force a gap above 0.060. Every panel avoiding them must include six specific lags, leaving one choice from six other lags. Thus the proof rules out 792 − 6 = 786 panels. These gaps bound ambiguity from below. They do not establish sharp extrema, success on the remaining panels, or a general impossibility theorem for other filters or correlation ranges.
