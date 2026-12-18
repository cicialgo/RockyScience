# Does randomization replace feedback in a five-shot clock lock?

**The best deterministic feedback policy beats even a randomized choice of
fixed panels.** Allowing a private coin to choose just the first pulse also
strictly improves on deterministic feedback. This extra comparison assumes the
fleet law is fixed before the coin is drawn. The original deterministic task
excludes this coin.

| Policy family | Deterministic worst risk | Randomized worst risk |
|---|---:|---:|
| Five pulses committed before any readings | 2.095530507465 | 2.092328028221 |
| Feedback after each shot | 1.993277901163 | 1.991095615535 |

The risk is measured in squared frequency-index units. Feedback reduces the
deterministic fixed-panel optimum by 4.8796%. Randomizing the first pulse
reduces the deterministic feedback optimum by another 0.1095% relative to
that optimum. These are results for one specified synthetic model.

## Reproduce offline

Use Python 3.9 or newer with assertions enabled. In this directory run

```sh
python3 -ISB risk.py
python3 -ISB risk.py | cmp - results.json
```

The first command writes only aggregate results to standard output. The
optional second compares them to [results.json](results.json). The program
uses one process, the standard library and no external input. No controller,
selected settings, calibration trace or specimen data are exported.

## Model

A clock keeps a latent frequency j in 0…6 and drive b in 0…2 for all five
shots. The two fleet laws independently weight these coordinates. Law A has
weights (1,2,3,5,7,10,14) and (2,3,1). Law B reverses the frequency weights
and uses (1,3,2). Each mass sums to 252. A controller chooses distinct
pulses along each path, then outputs a lock k in 0…6 with loss (j−k)².

The script reconstructs the ten Bernoulli profiles by right-handed Bloch
rotations. Detuning is D = 0.44(j−3), drive R = 2.9(1+0.085(b−1)), pulse
angle π√(R²+D²)/5.8 and axis proportional to (R cos p, R sin p, D).
Start each shot at the north pole and apply the phase-zero pulse. Rotate
about z by DT and attenuate the transverse components by exp(−0.095T).
Times T are 0.8, 1.7, 2.9, 4.3 and 6.2, each with final pulse phase 0.17T
or 0.17T+π/2. The success probability is floor(32(1+0.92z)+0.5)/64 at
the final z. Shot outcomes are conditionally independent.

The implementation checks the rotations against a trigonometric expansion.
The nearest rounding boundary is about 0.00387 numerator units away in
floating point. This check does not provide an interval proof of rounding.
All risk computations **after quantization** use exact integers and fractions.
The JSON includes the SHA-256 digest of the 210 one-byte numerators in
frequency, drive, then pulse order, with pulse varying fastest.

## Optimality checks

Let (x,y) denote a policy's two unconditional risk contributions, scaled by
C = 252 · 64⁵. A partial state records the queried set and its subset of
positive outcomes. The sufficient state follows from the product likelihood.
There are 4,521 nonterminal and 8,064 terminal states. Each terminal vector
comes from an exact moment calculation for its lock. When a pulse is
selected, add the child vectors because the probabilities of both branches
are already included. For fixed panels enumerate all 252 choices. A fixed
panel still has a separate lock decision for each of its 32 outcome strings.

**Pure policies.** Minimize ax+by for positive weights by backward induction.
This yields a lower bound at every subtree and one achievable worst-risk
numerator U at the root. A pure policy that could improve U has weighted
cost at most (a+b)U. Pass each child its parent cap minus its sibling's
lower bound. For states reachable through multiple routes, keep the largest
cap. Then build all surviving risk pairs bottom up, discarding only pairs
over the cap or dominated coordinatewise. Neither omission can improve any
ancestor. For a fixed panel use the same argument on successive outcome
strings, reserving the minimum costs of the remaining strings. Taking the
smallest max(x,y) gives **539,346,994,032** for feedback and
**567,014,804,832** for fixed panels. The script obtains each answer twice,
once with equal weights and once with the unequal supporting weights below.

**Mixed policies.** A private random draw can select a complete deterministic
policy before acquisition. This also covers later private random decisions by
drawing the full random tape in advance. For any positive a,b, minimizing
ax+by gives a value L. Every mixture has worst risk at least L/((a+b)C).
The script starts with the policies favoring each fleet law and repeatedly
minimizes along the normal to their joining segment. It stops when a supporting
line contains attainable points on both sides of x=y. A convex combination
then reaches equality in the bound. All weights, L and exact rational risks
are reported.

A second pass propagates the smallest and largest attainable x−y along the
minimizing branches only. At the feedback optimum two distinct first pulses
are tight. Each admits both signs through deterministic continuations.
Choosing opposite signs under distinct first pulses implements the optimum
with a single random choice of first action. For fixed panels only one panel
is tight and its two signs arise from one terminal decision tie. Thus even
allowing random terminal decisions in addition to random panel selection
cannot close the gap to deterministic feedback.
