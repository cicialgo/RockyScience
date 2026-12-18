# Lorenz-96 forward forecasts

From `python3 -m rockyscience tui`, run this command outside a lab. It uses a local C99 compiler, the supplied design vector and default coefficients. No task measurements are taken.

```text
probe phys {"op":"lorenz96_forecast","x0":[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]}
```

This uniform example gives `u19_480` about 3.09240495 and `u19_520` about 3.31265810. The operation runs two forward trajectories. A caller doing data assimilation must supply the observations, objective, derivatives and optimizer separately.

## Coordinates and time

`x0` contains 24 dimensionless control values. The model starts at `u[j] = 1 + 3*x0[j]`. PX03 restricts its design to the unit cube. The public calculator accepts finite values outside that design range and cannot certify task feasibility. `kappa` is the scalar drag coefficient (default 1). `dF` is a stationary 24-component forcing anomaly (default all zeros). Each run starts from the same initial state and uses its own scalar forcing F.

```text
du[j]/dt = (u[j+1] - u[j-2]) * u[j-1] - kappa*u[j] + F + dF[j]
```

Indices wrap modulo 24. The C99 kernel takes 32 explicit midpoint steps with step size 0.025. At steps 8, 16, 24 and 32 it reports sites 0, 3, 6, 9, 12, 15, 18 and 21 in that order. Each observation array is flattened by time, then site.

## Response migration

The legacy request name `lorenz96_4dvar` remains accepted. Both spellings echo the requested `op` and return the same corrected fields. The old energy labels are removed. Existing readers should rename both keys and treat the values as signed state components. The kernel computes no energy observable here.

| Forcing F | Unchanged observations | Old key | Correct key | Value |
|---|---|---|---|---|
| 4.80 | `obs_F4p8` | `energy_4p8` | `u19_480` | Zero-based site 19 at time 0.8 |
| 5.20 | `obs_F5p2` | `energy_5p2` | `u19_520` | Zero-based site 19 at time 0.8 |

These are the last two numbers after the 64 station readings in [the C99 output](rockyscience/packs/physics_sim/kernels.c#L976). The last site reported in each station array is 21. Site 19 is a separate output. This correction concerns the public calculator only. Archived evaluator inputs and benchmark scores are unchanged.

## Independent check

Run `python3 -ISB tests/test_forecast.py -v` with Python 3.10+ and an existing system C99 compiler. The [test](tests/test_forecast.py) compares all 66 values for asymmetric inputs with a 50-digit decimal midpoint implementation using cyclic rotations. It also checks the closed-form discrete solution for homogeneous trajectories, including negative endpoint values. These checks cover specified inputs and discrete time stepping. They do not establish a global discretization error bound.
