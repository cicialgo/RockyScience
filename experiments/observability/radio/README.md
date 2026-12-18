# When local precision misses a polarized sky

In a five-station interferometer with a six-block budget, **at most 7.0345%** of the distinct unordered observing sets can identify all 65 real parameters locally. Even a full-rank differential can hide a discrete ambiguity. In a public numerical example, 16 skies give the same complex correlations and the same Jacobian. Changing just one source gives substantially different correlations between the measured bands.

Only **1.5632%** of all sets pass the necessary local tests *and* exclude this particular phase ambiguity over the entire allowed rotation interval. Passing these tests does not guarantee full rank, acceptable conditioning or global recovery. The percentages describe uniform sampling of distinct blocks without replacement. They do not estimate the performance of an adaptive observer.

## Reproduce offline

Run `python3 -ISB reproduce.py` from this directory with Python 3.9 or later. The script reads no files and needs only the standard library. [results.json](results.json) records the expected counts and numerical checks. The counts are exact. Floating-point residuals can differ across platforms. The demonstration generates an independent synthetic sky using elementary functions. It contains no observational records, agent runs or fitted parameters.

## Measurement law

An observing block selects one of four types, one band index n in −4,…,4, and one turn t in 0,…,5. CP and CX observe a known calibrator. SP and SX observe four science sources. P records both parallel correlations RR, LL. X records the crossed pair RL, LR. Each block observes the five directed station pairs j to (j+1) mod 5. Counts use all 216 block labels, so two turns of a calibrator remain distinct choices even if they give the same measurements.

The relative frequency is f = (1+n/12)^(−1/2) and ℓ = log f. Rotate each baseline vector counterclockwise by πt/8, obtaining (a,b). For an individual source the visibility before the station gains is the appropriate entry of

```text
                                      [ 1+V                 p exp(i(χ+2nρ)) ]
exp(L + αℓ − 2πif(au+bv))   times    [ p exp(−i(χ+2nρ))   1−V             ].
```

Sum over science sources or use a single calibrator at the origin with L=α=V=χ=ρ=0 and p=0.25. Each feed k has gain exp(gₖ+sₖℓ+i(φₖ+dⱼ(f−1))) where j is its station. Use the first feed gain times the conjugate of the second. R precedes L at every station. The reference R feed phase and first station delay are zero. This leaves 10 log gains, 10 gain slopes, nine phases and four station delays, in addition to eight real parameters (u,v,L,α,V,p,χ,ρ) per science source. The instrument and source coordinates used in the numerical example appear in [reproduce.py](reproduce.py).

The physical ranges are |g|≤0.10, |s|≤0.35, |φ|≤0.20, |d|≤0.70, source coordinates within 0.012 of each listed nominal coordinate, L in [−0.35,0.15], α in [−1.25,0.40], |V|≤0.12, p in [0.09,0.31], |χ|≤π and |ρ|≤1.54. Local identifiability uses the real Jacobian of the unrounded components with respect to all parameters. A perturbation in its null space suffices to show rank deficiency, even at a generation boundary where the perturbation might point outside the box.

## Necessary conditions for local rank 65

1. **At least one SP block.** Only SP contains the science circular fraction V.
2. **At least two distinct SX bands.** A single band sees only χ+2nρ. A change in ρ can be cancelled by shifting χ. With no SX the linear polarization is unobserved.
3. **At least one CX block.** Without CX, add a common phase to every L feed and the same phase to all science χ values. Parallel hands cancel the phase. In RL and LR the source and instrument shifts cancel.
4. **At least one CP block.** Add a constant c to all R log gains and −c to all L log gains. X gains do not change. In the science P channel an opposite rescaling of the per-hand fluxes cancels the gain change. For each source define A=(1+V) exp(−2c), B=(1−V) exp(2c), and K=(A+B)/2. Replace L by L+log K, V by (A−B)/(A+B), and p by p/K. Both P and X source measurements remain fixed. This nontrivial continuous ambiguity suffices locally at c=0.
5. **Either CP or SP must use at least two distinct bands.** Suppose CP only uses ℓ₀ and SP only uses ℓ₁. Apply the same opposite R/L log-gain shifts as in step 4, now with c(ℓ)=b(ℓ−ℓ₀). This affine function of ℓ is available through g and s. CP is unchanged. Apply the step 4 source replacements using c(ℓ₁). All observed SP outputs agree, and crossed components still agree at every frequency.
6. **The calibrator needs at least two distinct bands across CP and CX.** Otherwise add b(ℓ−ℓ₀) to all log gains in both hands. For every science source replace L by L+2bℓ₀ and α by α−2b. Calibrator and science measurements stay unchanged.

Thus five blocks cannot suffice. Six leave exactly two possible type allocations in CP, CX, SP, SX order. Changing the turn cannot repair any of these failures.

| Type | Required allocation | Additional frequency restrictions | Number of sets |
|---|---|---|---:|
| A | 2, 1, 1, 2 | Two distinct CP bands and two distinct SX bands | 4,897,760,256 |
| B | 1, 1, 2, 2 | CP and CX bands differ, and both SP and SX use two distinct bands each | 4,353,564,672 |

One single block has 54 choices. Two blocks of one type on different bands have D = C(9,2) × 6² = 1,296 choices. Hence A has D² × 54² sets and B has D² × 9 × 8 × 6² sets. Their sum is 9,251,324,928 out of C(216,6) = 131,513,824,548. The script independently enumerates occupied type-band cells, weighting them by the ways of filling their turn slots. It checks this count and the spacing histogram. The result is an **upper bound** on full-rank sets. No sufficiency of these types is assumed.

## A discrete alias survives local calibration

Both types use two distinct SX bands n₁ < n₂. Write k=n₂−n₁. Change one source by

```text
ρ′ = ρ + δ,      χ′ = χ − 2n₁δ   (mod 2π),       δ = ±π/k.
```

This changes the linear polarization phase by 2(n−n₁)δ, a multiple of 2π at both measured bands. All SP and calibrator components are independent of this change. SX coefficients and their first derivatives are identical at the two parameter points, including derivatives with respect to position and station calibration. When the real Jacobian J has full column rank, the covariance derived from (JᵀJ)⁻¹ is therefore the same. Equality holds in the unrounded mathematical model.

* If k≥3, one can always choose the sign toward the origin since π/k < 1.54. Four independent choices of staying or moving give **at least 16 distinct rotation vectors** for every allowed sky. Higher multiples can give more. The count of candidate sets in this class is 5,396,606,208.
* For k=2 some skies admit aliases. A given ρ permits a shifted member when |ρ|≥π/2−1.54. The count of candidate sets here is 1,798,868,736.
* For k=1 the smallest nonzero spacing in ρ for this phase ambiguity is π, exceeding the full interval width 3.08. This excludes the specific ambiguity for all allowed skies. Eight of the 36 unordered band pairs are adjacent, leaving 2,055,849,984 sets. Other ambiguities remain possible.

At the midpoint band (n₁+n₂)/2, the changed source reverses its crossed component. When only that source changes, the absolute difference in each crossed complex visibility is 2 |G₁G₂| exp(L+αℓ) p. Since |ℓ|≤log(1.5)/2, the ranges imply

```text
|Δvisibility| ≥ 0.18 exp(−0.55 − 1.95 log(1.5)/2) > 0.0699.
```

This midpoint may be fractional. The statement compares physical predictions there, without assuming any particular future measurement schedule.

## Independent numerical illustration

The script uses bands −2 and 2 on the science crossed channels. At a deterministic public specimen, pivoted orthogonalization with two projections gives rank 65 at both 10⁻⁷ and 10⁻¹⁰ absolute tolerances. Richardson-extrapolated centered differences check all 7,800 Jacobian entries. Across 16 constructed rotation vectors, the maximum differences in the complex observations and the real derivatives are below 10⁻¹² and 10⁻¹¹, respectively. Over all individual source changes and measured hand pairs at the midpoint, the minimum complex difference is approximately 0.2655.

The numerical illustration shows why local uncertainty alone can miss a large prediction difference. The structural counts and the alias identity follow from the equations independently of that floating-point rank estimate.
