# Six exposures for local identification in blind scanning diffraction

**Exactly 941,192 of 67,945,521 six-exposure sets have generic local rank 101 in this camera model.** The other sets cannot have that rank at any specimen. Every set of at most five exposures is deficient. The fraction 1.3852% is an upper bound on the chance that a uniformly sampled set of six distinct exposures permits full local identification. It is not an agent success rate.

The proof has two parts. Coverage and parity give an unconditional obstruction independent of defocus, noise and parameter values. An exact polynomial certificate shows that this count is sharp for generic rank of the specified unrounded intensity map. Even a surviving design may be ill conditioned, and local rank does not establish global recovery, statistical accuracy or successful inversion of rounded data.

## Reproduce

Run with Python 3.9 or later and the standard library. The three programs are independent. None reads study records or external inputs.

```sh
python3 -ISB reproduce.py
python3 -ISB certificate.py
python3 -ISB crosscheck.py
```

The expected outputs are [counts.json](counts.json), [certificate.json](certificate.json) and [crosscheck.json](crosscheck.json). The first program uses exact integers for counting and rational-rank elimination. The other two use different prime fields, values, blur coefficients and derivative algorithms. The examples contain no fitted parameters or calibration readings. The algebraic argument below connects the finite calculations to the real instrument. The scripts do not formalize the proof of transcendence.

## 1. Instrument and rank

Let O be a 6 by 6 specimen and Q a 4 by 4 illumination. All complex entries are nonzero. The 106 real variables consist of the log amplitudes and phases of both arrays and two detector mixing coefficients h,v. The specimen has log amplitudes in [−0.16,0.16] and phases in [−0.70,0.70]. The illumination has log amplitude corrections in [−0.12,0.12] and phase corrections in [−0.33,0.33]. For indices a,b in 0..3 put u = a−1.5 and w = b−1.5. Absorb the known nonzero factor

```text
exp(−0.08(u²+w²) + i(0.22u²w − 0.14uw²))
```

into Q. Both h and v range over [0.02,0.06]. A setting consists of an offset t in {0,1,2}² and an integer plane d in {−3,…,3}. For j = (a,b), the exit wave is

```text
W[j] = O[t+j] Q[j] exp(i d (u² + 0.8 w²)/4).
```

At detector position (r,s) in {0,…,5}², sum W[a,b] times exp(−2πi(ra+sb)/6) over the illumination grid. The ideal intensity D is the squared modulus of this sum divided by 36. The camera reports

```text
I[r,s] = D[r,s] + h (D[r,s−1] + D[r,s+1] − 2D[r,s])
                + v (D[r−1,s] + D[r+1,s] − 2D[r,s]).
```

Detector indices wrap modulo six. Suppress flat detector indices 0, 1, 5, 6 and 30 **after** mixing, in row-major order. A six-exposure Jacobian of the remaining unrounded measurements has 186 rows and 106 columns.

Five independent parameter changes leave intensities invariant. One rescales O and Q reciprocally. Two add independent constant phases. Two apply opposite linear phase ramps in the two coordinates. At each offset the ramps contribute a constant phase across the illuminated window. Thus rank cannot exceed 101. Full rank here means 101, or local identifiability modulo these continuous symmetries. The differential uses all real tangent directions, including at endpoints of the generation ranges. At interior points rank 101 gives local injectivity on a transverse slice by the inverse function theorem.

## 2. Obstruction for all specimens

Each outer specimen corner is illuminated at just one offset. The four mandatory offsets are (0,0), (0,2), (2,0) and (2,2). Missing any one leaves the corresponding specimen log amplitude and phase unconstrained. Neither single-site perturbation belongs to the five-dimensional symmetry space.

All four corner offsets are even in both coordinates. Suppose the chosen offsets fail to span the two-dimensional vector space over the field of two elements after reduction modulo two. There is then a nonzero pair (a,b) modulo two with a x + b y even for every selected offset (x,y). Write χ(m,n) = (−1)^(a m + b n). Add εχ to the specimen log amplitudes and subtract εχ on the illumination grid. Since χ(t+j) = χ(j), every exit wave is unchanged for every plane. This perturbation is nonconstant, hence independent of reciprocal scaling and the phase freedoms. The same construction on phases supplies an additional invisible direction. At a boundary the identities still apply to the unconstrained differential. In the interior they hold for a neighborhood of ε = 0.

Five settings leave at most one extra offset after corner coverage. One vector cannot span two dimensions. Even for six settings the remaining two offsets must have distinct nonzero parities. Their three possible parity classes have respectively two, two and one spatial representatives. With seven planes each this gives

```text
7^4 (14×14 + 14×7 + 14×7) = 941,192
C(63,6) = 67,945,521
941,192 / 67,945,521 = 134,456 / 9,706,503.
```

Plane choices and coverage have both been counted. In particular, two planes at one offset do not count as different offsets. Of 2,614,689 six-setting sets covering all four corners, 1,673,497 still fail parity. This necessary condition applies along any realized path of an adaptive policy. The uniform probability calculation assumes sampling without replacement from the full menu.

### Independent integer rank bound

[reproduce.py](reproduce.py) considers an idealized instrument reporting all exit log amplitudes and all within-frame phase differences relative to the first site, plus the detector parameters. Every retained intensity factors through that information. Its linear amplitude rows have a one at each of the incident specimen and illumination sites. Its phase rows subtract the first incidence row in each frame. Their rational ranks plus two bound the intensity rank. The count of settings using an exact support of m offsets is the coefficient of tⁿ in ((1+t)⁷−1)ᵐ. The script cross-checks by inclusion-exclusion and tests each parity null vector directly. Covered six-exposure sets split into 177,674 with upper bound 95, 1,495,823 with upper bound 99 and 941,192 with upper bound 101. The last group has eight distinct spatial supports.

## 3. Sharpness of the count in the real model

**Polynomial reduction.** Use independent real and imaginary parts of the complex O and Q as indeterminates. Log-amplitude and phase tangent columns still have polynomial expressions. For each incident term W their derivatives are W and iW respectively, with conjugate derivatives conjugate(W) and −i conjugate(W). The known illumination factor was absorbed into Q in Section 1. Every defocus multiplier is an integer power of a common number

```text
ξ = exp(i/80),   exponent = d [5(2a−3)² + 4(2b−3)²].
```

Conjugation replaces each power by its inverse. The Fourier basis and i lie in the twelfth cyclotomic field with ζ = exp(2πi/12), i = ζ³ and the Fourier factor ζ^(−2(ra+sb)). After multiplying all intensities by 36, each Jacobian entry is a polynomial in the 104 real components and h,v, and a Laurent polynomial in a formal variable Z replacing ξ. Its coefficients belong to the ring of cyclotomic integers generated by ζ. Neither row scaling nor this use of Cartesian values to evaluate the original tangent columns changes rank.

**Finite calculation.** For each of the eight supports specialize Z to 1, so that the same six-frame matrix can be used for every assignment of planes to that support. [certificate.py](certificate.py) reduces the cyclotomic ring modulo 65,521 via ζ ↦ 11,835. It checks primality by trial division, order 12 and the relation ζ⁴−ζ²+1=0. The script evaluates real and imaginary components at explicit integers, with conjugation performed symbolically **before** reduction. No finite-field complex conjugation is assumed. The formal choice h=v=0 simplifies the specialization while retaining both blur derivative columns. A witness may be outside the physical range.

Column ordering is 52 log amplitudes, 52 phases, h,v, with specimen before illumination. Omitting zero-based columns 0, 52, 88, 91, 100 leaves 101. The five symmetry directions restricted to these coordinates have determinant of absolute value nine. The three selected illumination phase coordinates include the origin and the two axial offsets of length three. This fixes a transverse slice. For each support, pivot selection in the resulting rectangular matrix specifies 101 ordered rows. The products of their nonzero elimination pivots give the following determinant residues in that row order.

```text
59022, 48242, 54987, 22490, 9262, 58214, 9681, 36742
```

A zero polynomial over the cyclotomic ring would map to zero under every such specialization. Thus for each support at least one 101-row minor is a nonzero polynomial at Z=1. The second program [crosscheck.py](crosscheck.py) uses prime 99,961, retains the division by 36, sets h=1/25 and v=1/20 and works with all columns. It constructs derivatives by symmetric differences on lines through the exit wave, exact for quadratic intensities, and on each linear blur axis. Among the ten supports with six distinct offsets including the corners it gives ranks 101 on eight and 99 on two.

**Arbitrary planes.** Fix any assignment of allowed planes on a surviving support. Its minor, using the same rows and columns as at Z=1, contains a coefficient of some monomial in the real variables that is a nonzero Laurent polynomial in Z over the cyclotomic field. Indeed its specialization at 1 is nonzero for at least one monomial. The Hermite–Lindemann theorem (the single-exponential case of Lindemann–Weierstrass) states that the exponential of any nonzero algebraic number is transcendental. Apply it to i/80. Multiplying by a power of Z clears negative exponents. A nonzero polynomial with algebraic coefficients cannot vanish at the transcendental ξ. The minor therefore remains nonzero as a polynomial in the real component variables for the actual planes. This step concerns the exact coefficients in the mathematical model, before floating-point rounding.

**Physical domain.** A nonzero polynomial in real variables with complex coefficients has a zero set of Lebesgue measure zero and empty interior. For each specimen and illumination entry the log-amplitude and phase map into the complex plane has nonsingular real Jacobian wherever the amplitude is nonzero. The fixed illumination factor is also invertible. Thus the interior of the parameter box maps to an open set and the nonzero minor holds outside a measure-zero subset of that box. This applies simultaneously to the finitely many eligible designs by taking a finite union of exceptional sets. Full rank also occurs arbitrarily close to the boundary, although this argument guarantees no rank at a particular boundary point. The conclusion is generic over continuous parameters. It is not a probability-one assertion for a discrete generator or for a chosen specimen. Conditioning, phase ambiguities beyond the local symmetries, quantization and noise are separate questions.

For the transcendence result used here, see the [Lindemann theorem](https://encyclopediaofmath.org/wiki/Lindemann_theorem) in the Encyclopedia of Mathematics.
