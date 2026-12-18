# Tracer transport under one uncertain measurement

A single synthetic pulse illustrates a decision reversal. Choosing the cartridge from a nominal launch favors outlet 1. With a meter uncertainty of 0.0015 of injected mass, minimizing worst-case breakthrough favors outlet 2. With a tighter uncertainty of 0.00025, outlet 1 wins again. The displayed reading and physical process stay fixed.

This constructed example isolates one measurement and one unknown mass transfer. It uses the nominal pulse of an earlier illustration, with a different observation model and uncertainty set. Its worst-case costs apply only to this example. It gives no empirical estimate of how often a reversal occurs.

## Reproduce

From this directory with Python 3.11 or newer, run

```sh
python3 -ISB reversal.py
python3 -ISB reversal.py | diff -u results.json -
```

All files needed for the calculation are here. The script verifies the digest of the unmodified public transport kernel and calls only its `simulate` function. The independent numerical check uses the Python standard library. No credentials, network, survey service or external data are needed. All indices start at zero.

## Physical setting

A unit pulse travels on a three-by-four pore grid with index i = 4r + c. For adjacent pores i and j, let Δr and Δc denote the changes from i to j. The transition rate is

    h [1 + 0.08 ((3 min(i,j) + max(i,j)) mod 5)] exp((a Δc + b Δr)/2).

The horizontal conductance h is 0.65 and the vertical conductance is 0.24. Column 0 drains to recovery state 12 at rate 0.70 exp(−a/2). Column 3 drains to outlet 13+r at rate 0.95 exp(a/2). All drains are absorbing. The diagonal of the continuous-time generator Q balances the outgoing rates in each row. Row i of exp(tQ) gives the state probabilities conditional on launch from pore i.

At nominal launch, 97.5% of mass is spread evenly across the twelve pores. Add 2.2% at pore 7 and 0.3% at pore 9. Allow an unknown amount d between −0.03 and 0.03 to move from pore 7 to pore 3. Both are right-edge pores. This represents uncertain partitioning of one feed between neighboring channels.

One sensor detects mass in pore 3 at time 1 under zero drive. The synthetic reading is 0.04318866, the nominal signal rounded to eight decimals. At the operating deadline t = 3.8, a = 1 and b = 0.06, a cartridge captures 90% of material flowing through the chosen outlet. The objective is uncaptured mass in all three outlets at that deadline. The cartridge leaves internal flow unchanged.

| Outlet | Nominal | Worst at ±0.0015 | Worst at ±0.00025 |
|---|---:|---:|---:|
| 0 | 0.50371893 | 0.51029610 | 0.50481513 |
| 1 | **0.49731759** | 0.50295202 | **0.49825665** |
| 2 | 0.49906076 | **0.49997506** | 0.49921315 |

Outlet 1's cost rises by about 0.546 per unit of positive transfer. Outlet 2's cost rises by only 0.089. The wider measurement interval admits a transfer above 1% of the pulse, enough to outweigh outlet 1's nominal advantage. The tighter interval permits less than 0.18%.

## Certificate and numerical checks

Linearity gives sensor response m + g d and cost p + h d for each cartridge, where g is positive. With reading y and absolute error limit E, all compatible transfers lie between (y − m − E)/g and (y − m + E)/g. Both endpoints satisfy the feed limits and yield nonnegative unit pulses. The script checks both endpoint readings exactly using rational arithmetic on the returned floating-point coefficients.

The maximum of p + h d occurs at one of those two endpoints. Independently, multiplying the sensor constraint by the signed weight w = h/g gives an upper bound p + w(y − m) + |w|E. The script verifies equality for every cartridge and both meter settings.

To check the numerical accuracy of the physical model, `check_physics.py` builds the stochastic jump matrix I + Q/5 from the equations above. It encloses each exponential using the adjacent decimal numbers around the correctly rounded value. Rounding down positive jump rates and subtracting upper rate bounds on the diagonal give a nonnegative lower matrix. The checker sums the first 85 nonnegative Poisson terms with 48-digit downward rounding. For each row the difference between one and its lower sum encloses all omitted probability, including truncation and rounding. The checker verifies that every returned entry is within ε = 1e−10 of the physical probability.

Every unit pulse therefore incurs at most ε sensor error and 2.1ε cost error. The exact compatible transfer interval contains the computed interval at E − ε and lies inside the interval at E + ε. The script bounds the true maximum from below and above using these nested intervals and the cost error. After those allowances the wider meter's winning margin exceeds 0.00297695 of injected mass and the tighter meter's exceeds 0.00095649.
