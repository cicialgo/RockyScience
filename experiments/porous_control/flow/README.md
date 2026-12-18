# Flow control under unknown local drag

This directory contains a self-contained synthetic numerical study and a solver-independent lower bound for reproducible offline verification.

## Reproduce offline

Use a local Python 3.11 or later. Only the standard library is required. From this directory run

```sh
python3 -ISB bound.py
python3 -ISB reproduce.py
```

The first command checks the exact rational arithmetic in [the proof](Bound.md). Its expected output is [inequalities.json](inequalities.json). The second command constructs all systems from deterministic public identifiers, fits all controllers and reports a summary for comparison with [expected.json](expected.json). Neither command downloads files or needs a credential, a compiler or GPU. Small floating-point variations are expected across Python versions. The 64 systems and 81 grid points per system form a finite numerical comparison.

## Analytic result

With 24 coupled sites and equal pressures on adjacent pairs, no load-affine controller can achieve maximum grouped velocity error 0.00059 at all three loads −1, 0 and 1 for zero viscosity perturbation. For a total-degree-three polynomial satisfying the tighter error criterion 0.00015, at least one actuator must have a positive pure quadratic coefficient of at least 1022679/1257925000. The argument works for every admissible medium and includes the signed-velocity term. The rational script verifies the numerical inequalities. The logic of the proof remains a mathematical argument, with no proof assistant dependency.

## Experiment

The finite Brinkman–Forchheimer model has 24 periodic axial velocity samples u_j and dimensionless gradients p_j.

```
p_j = a_j [1 + 0.15 y cos(π j/4)] u_j
      + [0.36 + 0.12 sin(π j/6)] |u_j| u_j
      + 0.45 (2u_j − u_(j−1) − u_(j+1)).
```

Each of 64 development media has a spatially heterogeneous vector a in [0.9,1.3]^24. The generator is defined explicitly in [reproduce.py](reproduce.py). It maps a public ordinal to reproducible coefficients using byte hashes. The study starts by estimating drag using six scans. Each supplies six mixed adjacent velocities, rounded to eight decimal places. The six input settings are fixed before fitting. The same estimate is used for all four controller orders.

For operating variables x and y in [−1,1] the desired pair mean at index i is 1 + 0.18 x sin(π i/6) + 0.15 y cos(π i/3). Each pair receives the same gradient at both sites, equal to 0.6 times its actuator plus 0.2 times each adjacent actuator around the ring. [The forward kernel](kernel.py) uses cyclic linear solves and implicit sensitivities. [The control solver](control.py) fits the drag by bounded successive least squares, determines setpoint pressures using forward sensitivities and recovers actuator values by solving the mixing equations. It uses the same 16 design points for all policies, the tensor product of the four roots of the fourth Chebyshev polynomial. Ordinary least squares is refit separately to all bivariate monomials through each total degree.

For a public retrospective check, evaluate all controllers on the fixed grid {−1,−0.75,...,1}² using the original generated drag. The grid was added after a pilot and a separate 25-setting evaluation on the same development media. Its results are dependent on those other checks. A medium meets the target if every pair at every grid point is within 0.00015 of its desired mean. The actuator ranges can be inspected separately in the output.

| Controller degree | Media meeting target | Worst absolute tracking error |
|---|---:|---:|
| 0 | 0/64 | 0.372323 |
| 1 | 0/64 | 0.0266993 |
| 2 | 64/64 | 0.000147636 |
| 3 | 64/64 | 0.000007140 |

The two highest degrees tie on the binary threshold, while the cubic fit achieves a smaller worst-case tracking error across the 20,736 grid evaluations on 64 media.

[The independent solver](independent.py) evaluates a nonuniform signed-load case by scalar Gauss–Seidel updates using 50-digit decimal arithmetic and exact radical representations of the periodic coefficients. It checks 24 states and 1,152 partial derivatives against numerical differences of its own response. These checks concern the discrete model. They do not quantify continuum discretization error.
