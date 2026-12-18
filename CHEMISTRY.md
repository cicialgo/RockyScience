# From a force measurement to a prediction

Use Python 3.10 or later. The force example also needs a local C99 compiler. Run it from the source directory.

```sh
python3 -ISB examples/06_force_fit.py
```

The example generates one synthetic structure with a 48-component force reading, fits a model and predicts forces for a displaced structure. The squared discrepancies on this second geometry are averaged over all 48 components before taking the square root. The example uses the same basis for the generator and the fitted model. A small error checks the implementation under that assumption. It provides no estimate of transfer to a different material.

The `mlff` operation `gupta_force_fit` takes a binary 16-site model and 1 to 16 records. Each record has `coords48` in angstrom and `forces48_eV_A` in eV per angstrom. Supply three Gaussian shapes `{rc,w}` in pair order 00, 01, 11. The operation evaluates the supplied C99 Gupta baseline, removes it from the recorded forces and constructs the analytic force derivatives with respect to each pair amplitude. QR with two orthogonalization passes solves for those three amplitudes. Missing or unresolved columns cause a rejection. The relative pivot is an algorithm diagnostic, not a condition number. Use the returned amplitudes in `gupta_eval` or `gupta_relax_modes` via the example's `apply_fit` helper. Keep the model, starting coordinates, solver and step policy with any reported minimum. Different local minima can have different internal modes.

## Electrostatic response and reaction rates

Start the TUI and enter the following commands outside a lab. Both use only the standard library.

```text
probe mlff {"op":"qeq_response","coords":[[0,0,0],[1,0,0]],"chi":[0,1],"hardness":[3,3],"softening":1,"field":[0,0,0]}
probe mlff {"op":"langer_rate","well":[[4,0],[0,2]],"saddle":[[-2,0],[0,1]],"mobility":[[1,0],[0,1]],"barrier":1,"kbt":0.1}
```

**Neutral QEq.** In consistent units with Coulomb factor one, the energy is the sum of `(chi_i - field · r_i) q_i + hardness_i q_i²/2` and one softened term `q_i q_j / sqrt(r_ij² + softening²)` for each unordered pair. For 2–64 sites the last charge is eliminated to satisfy neutrality. Cholesky on the constrained Hessian yields the charges and the three field derivatives. The operation returns the energy, zero-field and applied-field dipoles, polarizability, analytic forces, projected stationarity residual, net charge and net force. The dimer has opposite charges of magnitude about 0.218065. A planar or linear cluster can have zero response along a normal direction. Use positive hardnesses and softening. An ill-conditioned response may be rejected. Small residuals alone do not guarantee accurate charge values.

**Overdamped Langer rate.** Supply symmetric two-dimensional Hessians at a stationary well and an index-one saddle, a positive definite mobility at the saddle and positive barrier and thermal energies in the same units. Derivatives and mobility must refer to the same coordinates. The growth rate is the positive eigenvalue of minus mobility times the saddle Hessian. Divide it by 2π, multiply by the square root of the well to absolute saddle determinant ratio, then by the Boltzmann factor. In the example the rate is `2 exp(-10)/π`. A log rate remains available when exponentiation underflows. Finding the stationary points and checking the harmonic, overdamped assumptions remain the caller's responsibility.

All three operations work on caller inputs. They have no access to hidden evaluation data. The research runs predate this interface.
