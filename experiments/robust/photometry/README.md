# Occultation photometry with incomplete surface coverage

How much can a future occultation change if two rotating-sphere surfaces fit the same photometry? In a deterministic rotating-sphere example, two physical patch maps reproduce **all 42 recorded values** yet differ by as much as **0.0900 in fractional depth** on a later pass. This study concerns a finite synthetic camera. There are no observational records, model responses or fitted measurement data in the public reproduction.

## Run offline

Use Python 3.9 or newer and the standard library. From this directory run `python3 -ISB reproduce.py`. [The reference output](results.json) includes the numerical rank counts and the simulated differences. The program reads no files. Only `reproduce.py`, `results.json`, `README.md` and `LICENSE` are needed for this public demonstration. The optional developer tests depend on the adjacent local experiment and belong outside a standalone distribution.

## Rotating-sphere quadrature

Use unit sphere radius. Sample 12 equal intervals in y = sine of latitude, and 48 equal longitude intervals, at their centers. Longitude advances f turns per orbit. At orbit t each sample has projected horizontal coordinate x = sqrt(1−y²) sin(angle) and direction cosine μ = sqrt(1−y²) cos(angle). Retain samples with μ > 10⁻¹². The 24 independently specified surface fractions span three latitude bands and eight longitudes. Each fraction s lies in [0,1] and spans four by six samples. The equator-on sphere rotates between occultations. Rotation during each event is neglected.

For wavelength w in nm, use the linear limb coefficient l = 0.65 − 0.0007(w−490) and the Planck brightness ratio c = expm1(14387769/(5700 w)) / expm1(14387769/(4100 w)). The contribution to normalized flux is

```text
4 μ (1 − l + l μ) (1 + (c − 1) s) / (576 (1 − l/3)).
```

A dark occluder of radius 0.42 masks a sample when its projected distance from the occluder center is at most 0.42. The vertical center coordinate is 0.36 cos(πt/16). Each of six selected calibration blocks measures unobscured flux and six horizontal positions −0.96, −0.59, −0.23, 0.15, 0.52, 0.91. The menu uses integer orbits 0 through 11 and bands 490 and 790 nm. The two bands may be observed on the same orbit. The later science signal uses 625 nm, horizontal position 0.12 and orbits 16 through 23. Fractional depth is blocked flux divided by unobscured flux.

## Why early monitoring leaves invisible directions

At orbits 0 through 7 the occluder's vertical coordinate is at least 0.36 cos(7π/16), greater than 0.07. Even its southern edge stays above −0.35. The northernmost sample in the southern latitude band is at −5/12. Every calibration block in this period therefore leaves its southern band untouched. All seven rows of one block have identical coefficients for these eight fractions and for the two constant background offsets, one per band. The part of the matrix formed by those ten columns has rank at most six. The other sixteen columns can add at most sixteen dimensions. The full system has **rank at most 22 out of 26**, at any of the three rotation rates.

The reflected argument holds at orbits 9 through 11 with an untouched northern band. Among C(24,6) = 134,596 six-block sets, at least C(16,6) + C(6,6) = **8,009** obey one of these two bounds. This is a lower bound on rank deficiency. Recovering every surface coefficient is a stronger demand than predicting one quantity.

An independent numerical sweep restricts the menu to six distinct orbits, alternating wavelengths in time order with 490 nm first. It enumerates all C(12,6) = 924 schedules. Column elimination with partial row pivoting and absolute tolerance 10⁻⁹ gives the counts below. Full numerical rank alone provides no guarantee of narrow intervals.

| Rotation in turns per orbit | Rank 26 of 924 | Matched codes in early example | Mean depth separation | Largest depth separation |
|---:|---:|---:|---:|---:|
| 0.19 | 871 | 42/42 | 0.03466 | 0.08999 |
| 0.27 | 885 | 42/42 | 0.03978 | 0.07828 |
| 0.36 | 831 | 42/42 | 0.03665 | 0.07202 |

For each example the first six consecutive orbits use the alternating bands. Start at 50% spot coverage on every patch. Project each future depth gradient in the eight southern variables onto the null space of the six southern brightness rows. Scale each nonzero direction to maximum absolute entry 0.49. Add or subtract it from the initial map and retain the pair with largest mean separation among these eight trials. This illustrative construction was chosen for visibility. No global maximization is claimed. It leaves both background offsets and individual errors at zero. The direct calculation confirms identical integer readings after rounding to 0.0002, with unrounded calibration differences below 2×10⁻¹⁷ on the reference machine. Each pair is admissible under the uncertainty model. Its separation gives a lower bound on the full range for the corresponding data.

## Global uncertainty and the two-pass decision

For a fixed rotation, let x contain the 24 spot fractions and the two common band offsets scaled into [0,1]. Each measured code restricts one affine flux to a slab of half-width 0.00035 around the reported center. That half-width combines prequantization error 0.00025 and half a step of 0.0002. Thus each rotation defines a bounded polytope. All nonempty polytopes matter.

Both blocked flux B and clear flux H are affine in x. H is positive because all allowed brightness ratios are positive and the disk has visible samples. To check a proposed upper limit z on B/H, maximize B−zH over each feasible polytope. Reverse the sign for a lower limit. A tight limit has maximum signed residual zero. For a pair of passes use the sum of both B terms and the sum of both H terms at the **same** x. Combining extrema obtained on different surfaces would relax the physical problem. Take the least favorable feasible rotation for each pair, then compare all 28 pairs.

The local reference implements fractional iterations with a two-phase simplex. For Ax ≤ b and 0 ≤ x ≤ 1, any nonnegative multiplier y proves

```text
cᵀx ≤ yᵀb + sum_j max(0, c_j − (Aᵀy)_j).
```

The bound follows by multiplying the inequalities by y and applying the unit box to the remainder. It lets the checker verify each reduced-cost certificate against the original inequalities. A negative bound for c = 0 excludes a rotation. The global optimization uses floating-point residual and gap checks at 10⁻⁸. Residuals are reported numerically. No interval arithmetic is used.

## Verification of the released study

Run `python3 -ISB reproduce.py` from this directory (or `python3 -ISB experiments/robust/reproduce.py` from the repository root) to recompute the numerical rank counts and depth separations against [`results.json`](results.json). During development, 15 independent keys gave 15 reference passes and 15 single-map controls that passed the witness check but failed global verification. No external data, session or network is used.
