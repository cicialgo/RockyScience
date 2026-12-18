# When to reveal feedback in a four-probe molecular design

For a synthetic family of four-particle potentials, when should an experimenter inspect measurements before selecting the next settings? Reading the first two results together, then adapting after the third, recovers **97.17% of the risk reduction** available from feedback after every measurement. All designs use exactly four distinct settings. The percentage concerns the gap between two decision rules for this finite prior.

## Offline replication

Use Python 3.9 or later with its standard library. Run from this directory.

```sh
python3 -ISB reproduce.py
```

This recomputes all risks, compares two optimization algorithms, integrates the selected policies forward and checks the physical derivatives. The reference output is [results.json](results.json). Last digits may depend on the math library. `python3 -ISB timing.py` runs the primary optimizer alone. The synthetic inputs, MIT license and all source files are local. No credential, network connection, molecular package or precomputed result is needed.

This is a retrospective analysis of the RockyScience calibration simulation. The fixed and fully sequential values were already known when [the analysis plan](PLAN.md) was written. The other six schedules use the same prior and objective. A further descriptive comparison of marginal benefits is labeled below. No agent runs were used.

## Experiment

Each setting can be used once and costs one unit. A batch of size *k* must be selected before any of its *k* readings become visible. The next choice can use every labeled reading from completed batches. The batch sizes are fixed in advance. Feedback rounds carry no charge. In all cases the final estimator can use all four readings. Risk is minimized separately within each schedule. Policies that change batch sizes after seeing readings lie outside the comparison.

[prior.json](prior.json) contains twelve equally weighted force fields, initial coordinates, velocities and masses, a menu of twelve measurement geometries, and the measurement parameters. All quantities are dimensionless. For each field, [fields.py](fields.py) runs 180 velocity-Verlet steps of length 0.025. Its targets are the final distance between sites 0 and 3, their relative radial velocity, and the derivative of that distance with respect to log mass of site 0. Divide these by 0.45, 0.20 and 1.6, respectively. **Risk is the expectation of the sum of the three squared errors** in these scaled units. A per-coordinate average would give one third of each listed risk.

For sites i < j at distance r, set s = j − i − 1. The pair energy is

```text
K[s] (r - B[s])^2 / 2 + (0.7/r)^12 + sum_{k=0..3} w[k] g[k](r)
g[k](r) = exp(-spread (r - centers[k])^2)
```

The total energy adds `w[4] sum_i rho[i]^2`, where each density sums g[2] over distances to every other site. K and B appear in [fields.py](fields.py) as K and BOND. For the pair indicated by a setting, the sensor projects half the force difference onto the unit vector from j to i, then centers that projection across fields. An independent Gaussian perturbation of standard deviation 0.15 is added to each reading. One common shift of −0.28, 0 or 0.28, with probabilities 1/4, 1/2 and 1/4, persists through all batches. The output is the bin below, between or above the cut points −0.36 and 0.36.

## Results

The recovered fraction equals the risk reduction from the best fixed design divided by the reduction from the best fixed design to full sequential feedback.

| Batch sizes | Feedback after readings | Optimal risk | Reduction from fixed | Fraction recovered |
|---|---|---:|---:|---:|
| 4 | none | 0.562936 | 0.00% | 0.00% |
| 1+3 | 1 | 0.472014 | 16.15% | 45.83% |
| 2+2 | 2 | 0.416649 | 25.99% | 73.73% |
| 3+1 | 3 | 0.417241 | 25.88% | 73.43% |
| 1+1+2 | 1, 2 | 0.399484 | 29.04% | 82.38% |
| 1+2+1 | 1, 3 | 0.392844 | 30.22% | 85.73% |
| 2+1+1 | 2, 3 | 0.370139 | 34.25% | 97.17% |
| 1+1+1+1 | 1, 2, 3 | 0.364524 | 35.25% | 100.00% |

With just one opportunity to adapt, feedback after two readings has only 0.000593 lower risk than after three. Under two opportunities, choosing the first two settings together costs 0.005614 in risk relative to full sequential feedback. The best single and double feedback schedules both include a cut after reading two.

**Exploratory marginal comparison.** For each pair of distinct cuts i and j, consider both choices of the other cut, present or absent. With A denoting that background, compute `R(A) - R(A+i) - R(A+j) + R(A+i+j)`. All six differences are positive (0.01155 to 0.09918). In this instance adding a feedback opportunity reduces risk less when another is already available. The results concern one specified synthetic distribution. They give no general guarantee for other priors, sensors, chemical systems, costs or agents.

## Verification

The observation likelihood factors given a field and the **same** shift across all readings. The unnormalized field weight at a terminal history is its prior times the shift-weighted sum of four-factor likelihood products. The predictor is the weighted mean of the three scaled outcomes. A leaf contributes its probability times its posterior mean squared error.

* [timing.py](timing.py) uses a top-down recursion. At each allowed decision point it enumerates every subset of unused settings of the next batch size, sums leaf contributions over every bin assignment and then minimizes. Probe-bin pairs remain linked. Permutations of a given labeled history have the same posterior and remaining menu.
* [verify.py](verify.py) starts from all 495 × 81 terminal histories and independently eliminates each batch in reverse. It integrates the Gaussian middle bin by symmetry and computes each leaf contribution as the sum over i < j of the product of the two field weights times squared target distance, divided by total weight. A separate forward traversal replays each optimal tree through 81 outcome strings and directly accumulates squared errors. Both calculations share the same field observables.
* [reproduce.py](reproduce.py) checks the two optimization results and forward risks within 5e−11 and all 19 strict inclusions between feedback sets. It compares the 12 complex-step log-mass sensitivities against Richardson-extrapolated centered differences. All 144 force projections are checked against differences of a separately implemented scalar energy. The absolute derivative tolerance is 1e−7.
