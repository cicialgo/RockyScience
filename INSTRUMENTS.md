# RockyScience · Eight physical instruments

Explore explicit physical hypotheses at a local terminal. Each experiment returns a simulated response and a numerical check. Start with `tour` to see eight examples side by side, then change one input and inspect the response.

## Quick start

Use Python 3.10 or later in a fresh extraction. These eight numerical models use the standard library. No network connection, account, compiler, model, package manager or installation is required.

```sh
python3 -m rockyscience tui
```

Enter these commands at the prompt.

```text
tour
example wave
wave {"p":[0.1,-0.3,0,0.2],"q":[0.3,0.2,-0.1,0],"x":[0,1,0,-1],"k":1.5,"column":9}
quit
```

The example uses k = 1.25. The next command changes it to 1.5. Compare the complex field at the four output ports. Total intensity stays at four to numerical precision even though the distribution changes. The last input selects a derivative with respect to the second incoming phase.

Use `example NAME` to print any of the eight editable commands and its result. All indices start at zero. Inputs are one-line JSON objects with finite real numbers. Complex values are [real, imaginary] pairs. Invalid requests print a diagnostic and keep the session open.

| Name | Forward calculation | What to vary | Numerical check |
|---|---|---|---|
| rig | Base with six mounted resonators | Load on one station | Seven force balances |
| ring | Forced 24-site dynamics | Initial state and forcing trial | 50-digit decimal replay |
| topology | Open chain | Site or frequency | Matrix solve and spectral identity |
| optical | Lossless multilayer film | Polarization or one thickness | Transfer matrix and flux |
| wave | Two phase screens | Phase or dimensionless wavenumber | Direct Fourier propagation and intensity |
| thermal | Nonlinear slab | One heating channel | Face fluxes and enthalpy |
| spin | Driven spin | Pulse quadratures | Complex matrix propagation and norm |
| flow | Periodic porous medium | Local pressure gradient | Scalar relaxation and work balance |

## Example inputs

```text
rig {"loads":[0,0,0,0,0,0],"omega":1,"order":[0,1,2,3,4,5]}
ring {"theta":[1,0,0,0,0,0,0,0,0,0,0,0,0],"trial":3}
topology {"defect":3,"freq":7,"site":8,"theta":[0.03,-0.02,0.01,0.04]}
optical {"angle":30,"pol":"s","thickness":[80,60,80,60,80,60,80,60,80,60,80,60,80,60,80,60,80,60,80,60,80,60,80,60],"wavelength":575}
wave {"column":9,"k":1.25,"p":[0.1,-0.3,0,0.2],"q":[0.3,0.2,-0.1,0],"x":[0,1,0,-1]}
thermal {"ambient":[0.2,0.3],"column":14,"initial":[0.25,0.25,0.25,0.25,0.25,0.25,0.25,0.25,0.25,0.25],"power":[0.8,0.3,0.2,0.1,0.8,0.3,0.2,0.1,0.8,0.3,0.2,0.1,0.8,0.3,0.2,0.1,0.8,0.3,0.2,0.1,0.8,0.3,0.2,0.1],"theta":[0.8,0.8,0.8,0.8,0.8,0.8,0.8,0.8,0.8,0.12,0.3,0.4,0.04,0.05]}
spin {"column":5,"pulse":[[0.5,0],[0,0.5],[-0.2,0.2]],"theta":[1,0.15,0.04,0.03,0.2]}
flow {"a":[1,1.2,1,1.2,1,1.2,1,1.2,1,1.2,1,1.2,1,1.2,1,1.2,1,1.2,1,1.2,1,1.2,1,1.2],"column":24,"pressure":[0.2,1.4,1,-0.9,0.2,1.4,1,-0.9,0.2,1.4,1,-0.9,0.2,1.4,1,-0.9,0.2,1.4,1,-0.9,0.2,1.4,1,-0.9]}
quit
```

## Inputs and conventions

**rig** returns complex displacements of the driven base and its six cartridges in mounting order. Permute the IDs 0 to 5 in `order`, supply six `loads` in [0,1] and choose angular frequency `omega` in [0.1,3]. The check substitutes the amplitudes into the seven force equations.

**ring** returns eight sites (0, 3, ..., 21) after steps 8, 16, 24 and 32 of a discrete Lorenz-96 system. The final signed site-19 state is reported separately as `u19`. Supply `theta` as one drag coefficient in [0.8,1.2] followed by twelve pairwise biases in [-0.6,0.6]. Integer `trial` indices 0 to 2 apply forcing 4.8 and trial 3 applies 5.2. Initial states also differ. The check independently recomputes all 33 values using decimal arithmetic and cyclic shifts.

**topology** evaluates a diagonal retarded Green function on an open 24-site chain. Supply four real `theta` coefficients in [-0.1,0.1], an integer `defect` cell in 0 to 11, an integer `site` in 0 to 23 and an integer `freq` in 2 to 18. The complex energy is freq/10 + 0.055i. An independent complex linear solve checks the response and the spectral identity –Im(G_ii) = 0.055 times the squared norm of column i of G. The four derivatives concern the real coefficients. A local response alone does not classify a topological phase.

**optical** evaluates a lossless stack of 24 alternating films. Supply `thickness` as 24 numbers in [0,1000] nm, `wavelength` in [350,850] nm, `angle` in [0,60] degrees and `pol` as "s" or "p". The Airy recurrence returns power reflectance and its 24 thickness derivatives in inverse nm. A separate characteristic-matrix calculation checks reflectance and power balance R + T = 1 at that one setting.

**wave** applies periodic scalar diffraction through two dispersive phase screens. The arrays `p`, `q` and `x` have the same length n in 2 to 48. Entries have magnitude strictly below 10,000. Incident phases are x in radians, and the two screens apply k p and k q with `k` in [0.5,2]. The returned field lists all n ports. Direct Fourier propagation independently checks the circulant response. The reported power residual compares total intensity with n. The phase residual checks the summed derivative associated with a uniform phase shift.

**thermal** evolves ten dimensionless temperatures for 36 midpoint steps. Supply 14 `theta` entries in [0.01,2]. Entries 0 to 8 are link conductivities. Entry 9 is a slope capped at 0.8. Entries 10 and 11 are boundary transfer strengths. Entries 12 and 13 are radiation strengths capped at 0.15. The ten `initial` and two `ambient` temperatures lie in [0,1.4]. Give 24 `power` values in [0,1], four channels for each of six consecutive six-step blocks. The output contains temperatures at steps 3, 9, 18, 27 and 36. Independent face fluxes give the net enthalpy change. Each derivative column is flattened by sample then site.

**spin** evolves a unit quaternion and two filtered input quadratures. Supply five `theta` entries (gain, detuning, intensity shift, cross-coupling and memory), plus `pulse` with 1 to 40 pairs. Entries lie in [-5,5], with memory further restricted to [0,1). Optional `offset` and `rf` are in [-5,5] with defaults 0 and 1. The first four returned values are the quaternion in scalar-first order. Independent SU(2) matrix propagation checks the state. Norm and tangent residuals check the unit sphere and its differential constraint.

**flow** solves a periodic steady Brinkman–Forchheimer balance for 24 signed velocities. Supply 24 local drag values `a` in [0.5,1.8], 24 signed gradients `pressure` in [-12,12] and optional `y` in [-1,1] (default 0) for spatially modulated viscosity. An independent scalar relaxation checks all velocities. Pressure work must balance local drag, quadratic dissipation and neighbor exchange.

## Derivative checks

Topology and optical check every coefficient. Wave, thermal, spin and flow report one tangent column per request. Use the optional integer `column` (default 0). For example, a flow column of 24 selects the first pressure gradient. The independent forward implementation is evaluated at two step sizes using fourth-order finite differences. Both estimates stay inside the input domain, with one-sided stencils near boundaries.

| Model | Column order | Coarse step | Absolute allowance | Relative allowance |
|---|---|---:|---:|---:|
| topology | theta | 4e-5 | 2e-8 | 2e-7 |
| optical | film thickness | 0.004 nm | 2e-9 | 2e-6 |
| wave | p, q, x | 1e-4 | 2e-7 | 2e-5 |
| thermal | theta, power | 1e-4 | 2e-7 | 2e-5 |
| spin | theta, then pulse pairs in time order | 1e-5 | 1e-6 | 3e-5 |
| flow | a, pressure | 2e-7 | 1e-6 | 2e-5 |

The fine step is half the coarse step. `derivative_max` reports the largest magnitude of the analytic versus fine difference. `step_difference_max` reports the largest change between estimates. For each component the larger discrepancy is divided by the absolute allowance plus the relative allowance times max(|analytic|,|fine|). The largest such ratio is `scaled_max`. An unresolved numerical check gives `consistent=false`. Sharp responses and numerical precision can limit the comparison. A mismatch alone cannot identify which computation is inaccurate.

A successful check concerns the numerical consistency of a supplied hypothesis. It does not establish agreement with observations, continuous-domain accuracy or benchmark performance.

## Verification and reuse

Run the local checks from the repository root.

```sh
python3 -SB -m unittest discover -s tests -p 'test_forward*.py' -v
```

Inside the terminal, enter `probe forward {"op":"guide"}` for all examples. The terminal registers the integrated adapter for this session. The eight shortcuts call the same code. All inputs describe public hypothetical configurations. None of these calls spends observations, updates a benchmark grade or reads a hidden apparatus. The preflight checks the bundled numerical routines in a trusted checkout. Review the code and verify the external archive digest before execution.

Released under the [MIT License](LICENSE).
