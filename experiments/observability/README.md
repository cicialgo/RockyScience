# What can the next measurement distinguish?

Run `python3 -ISB reproduce.py` in this directory using Python 3.10 or later. The physical examples use synthetic parameters and the design counts require no observations. The scripts reproduce their own calculations from equations and settings, independently of any model performance.

| Question | Result | Reproduce |
|---|---|---|
| Can two spectra agree for every frequency and still imply different transport? | Reversing the flux in an ideal unbiased four-cavity ring leaves all local spectra unchanged. At the stated operating point the adjacent-port powers differ by a factor of 65. | [Exact example](photon/README.md) |
| Is full local rank enough to predict an unmeasured frequency? | A rank-65 example has 16 possible skies with matching data and Jacobians. A midpoint measurement separates a particular pair. | [Interferometry](radio/README.md) |
| Can an elastic plate be reconstructed accurately once its linearized model has full rank? | Of 2,048 fixed designs, 239 have full nominal rank and 13 also meet the noise target. | [Two calculations](plate/README.md) |
| Can the same measurements calibrate three detectors and determine 63 moments? | Out of 128,520 covers of the observables, 116,428 have full joint rank and 14,459 meet the stated precision. | [Enumeration](cover/README.md) and [independent computation](polar_verify/README.md) |

## Try a different plan

From the source root run `python3 -m rockyscience tui` and enter `design`. Choose an instrument to get an editable example. Enter `design PI03 help` or substitute another ID to inspect the operator arguments. The example command `design radio` adds a separate teaching demonstration of the two-sky comparison. The ring illustrates a mechanism on a smaller graph than the PL03 lattice. The counts concern settings and specified precision models. They cannot be used to estimate model performance.

[Study protocol](Protocol.md) describes the separate development experiment. The four preview functions run on user-specified settings. Each is evaluated under its own conventions for nominal rank, projected drift or nonzero moments. Only the simulation operators and public equations are shared with this teaching interface.
