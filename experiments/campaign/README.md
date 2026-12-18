# How often should a physical experiment wait for feedback?

The cheapest reliable measurement plan depends on the experiment and the cost of stopping for a decision. For three synthetic instruments we can compute the exact trade-off for a **predeclared sequence of batch sizes**. Within a batch all settings are committed together. A new batch may use the previous replies. Let a reading cost one unit and let each decision between batches cost an additional λ ≥ 0. These are accounting units. They do not model elapsed laboratory time, simultaneous apparatus use or early stopping.

| Instrument and identification target | Minimum fixed readings | Minimum readings with feedback | Fewest feedback decisions at this minimum | Minimum cost |
|---|---:|---:|---:|---|
| 32 spin rings, one arbitrary corrupted code | 6 | 5 | 1 | min(6, 5 + λ) |
| 120 film orders, one shared unknown gain | 5 | 4 | 1 | min(5, 4 + λ) |
| 48 mass sequences, increasing snapshot times | 4 | 3 | 2 | min(4, 3 + 2λ) |

At a feedback cost of 0.75, the spin and film experiments benefit from waiting. In the particle experiment the best fixed plan costs 4 and a reliable three-reading plan costs 4.5. At the crossover points of 1, 1 and 0.5 the two designs tie. The lower bounds follow from the minimum counts in the table. A plan using at least as many readings as the fixed optimum cannot cost less for λ ≥ 0. At the smaller count the computations below give both the required number of feedback decisions and a feasible plan.

These counts describe model families. They do not measure an agent's probability of solving a task. In particular the spin and film tasks require a six- or five-channel panel that works independently of the sampled specimen. Shorter adaptive plans are separate research calculations.

## Reproduce

From this directory run `python3 -ISB reproduce.py --science-only`. All components use Python 3.10 or later and the standard library. With Lean 4.32.0 already installed, add `--lean /absolute/path/to/lean`. Omitting `--science-only` also checks the [paired results](results/README.md). The workbench includes [interactive forward operators](../../CAMPAIGN.md). These calculations require no model account. Exclude this directory from model inputs.

## Spin spectroscopy

A [five-site Hamiltonian](manybody/README.md) defines the observations. An independent real symmetric solver agrees with the complex sector solver on all 800 spectral intensities. Quantization has a numerical margin above 0.00037 bin units. No fixed five-scan panel corrects one arbitrary code change. Exactly 15 of 177,100 six-scan panels do. Four fully adaptive scans cannot suffice.

For a reply to the first batch, discard candidates with more than one disagreement. A surviving candidate has a residual corruption budget of zero or one. Two candidates can still be confused after a fixed final batch precisely when the distance between their clean suffixes is at most the sum of their residual budgets. See [the Lean proof](theory/README.md). The [search](manybody/timing.py) checks 4,992 possible records for each of 91 successful prefixes. Prefixes are unordered sets, without replacement. A feasible prefix admits some remaining batch for every reply.

| Scan counts before and after feedback | 1 + 4 | 2 + 3 | 3 + 2 | 4 + 1 |
|---|---:|---:|---:|---:|
| Feasible first batches / possible first batches | 2/25 | 40/300 | 46/2,300 | 3/12,650 |

## Optical calibration

The [independent optical solver](birefringence/selftest.py) enforces continuity of the two transverse field components and their magnetic counterparts at each interface. The exit medium has refractive index 1.46. Use wavelengths 437 + 21j nm for j from 0 through 17. Average three incoherent spectral lines at offsets −3, 0 and 3 nm with weights 1/4, 1/2 and 1/4. For analyzed power P the detector returns floor(16 × round(10⁸ P) × G / 10¹²), with integer gain G between 8,000 and 12,000.

Only 4 of 8,568 five-channel panels work for every order and gain. All 480,120 combinations of order and stable gain reduce to 6,138 distinct order and full-code states. [Branch enumeration](birefringence/timing.py) rules out three fully adaptive exposures. Four with one feedback decision work for 8/18, 85/153 and 84/816 first batches at splits 1 + 3, 2 + 2 and 3 + 1. When gain varies independently at every exposure, 16 pairs of orders can give the same record even on all 18 channels. Only the order must be identified.

## Collision trajectories

The four masses are permutations of (1,2,3,5) or (1,2,3,6). Specular walls at 0 and 1,000 bound their elastic flight. Initial positions are 117, 386, 564 and 854, and velocities are 37, −27, 19 and −32. Each observation chooses the left or right wall and an increasing time from 10 to 100 in steps of five. Divide the distance to the nearest particle from that wall by 100, round down and cap at 3.

An [independent exact-rational integrator](dynamics/direct.py) checks 1,824 observation codes. Of 62,016 fixed four-snapshot schedules, 97 identify all mass sequences. Two snapshots give at most 16 records. For three, [dynamic programming](dynamics/timing.py) maximizes the number of distinct records by summing the best count from each child. Run `python3 -ISB dynamics/timing.py --witness` for policies.

| Batches | 3 | 1 + 2 | 2 + 1 | 1 + 1 + 1 |
|---|---:|---:|---:|---:|
| Most distinct records | 40 | 47 | 47 | 48 |
| Initial batches reaching the maximum | 11/7,752 | 1/34 | 2/612 | 4/34 |
| Most uniquely identified orders | 34 | 46 | 46 | 48 |
| Initial batches reaching this second maximum | 1/7,752 | 1/34 | 2/612 | 4/34 |

These objectives give different credit to an ambiguous record. A decoder forced to choose one answer can get one order per record right under a uniform prior. A decoder requiring certainty can only certify records with one compatible order. We optimize both objectives separately. At each terminal branch the reward is either the number of records or the number with exactly one order. Both rewards add over disjoint branches.

One fixed schedule achieves both optima. Its 40 records include 34 singletons, four pairs and two triples. Each optimal one-wait schedule attaining 47 records leaves exactly one pair ambiguous. Only the two-wait plan can certify all 48 orders with three snapshots. These counts refer to the public model population.

## Transfer to unobserved frequencies

The fourth example studies continuous admittance fields. Each edge of a unit square contributes half its patch admittance g + iωc, and each node has shunt 0.009 + 0.030iω. The [validation program](impedance/validate.py) specifies a reproducible smooth sheet independent of the model trials. It checks 260 voltage or heating values against a second solver with a different node ordering and compares 960 derivative entries with central differences.

Use a common real unit current vector in two operating modes. Their useful energies are real quadratic forms. The best single-mode drives achieve only 0.00204 and 0.00302, respectively, in their worse mode. A compromise reaches approximately 0.04778016192487. The maximum eigenvalue of any convex combination of the two forms upper-bounds the attainable minimum. The candidate and a shifted-matrix positivity check [close the numerical gap](impedance/heating.py) to less than 10⁻¹⁰. This is a floating-point check on the specified sheet. Full local sensitivity rank does not establish global identifiability.

## Scope and evidence

The combinatorics use the exact discrete codes once computed. Spin and optical codes rely on two independent numerical forward implementations with margin checks. The collision observation codes use rational arithmetic. The Lean proof covers the decoding criterion. Neither numerical physics nor the exhaustive searches are formalized in Lean. The [frozen pilot protocol](Protocol.md) records the separate model experiment and its limitations.
