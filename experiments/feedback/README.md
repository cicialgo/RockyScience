# How much does the timing of feedback matter?

Use three distinct settings on the same synthetic six-resonator array. In the primary condition the two readout channels have independent calibration offsets which stay fixed during an experiment. Returning both readings together before the last choice resolves 6,426 states. Allowing a decision after each reading resolves all 6,480. The 54 additional states quantify the value of the second opportunity to change the design. This is an exact finite calculation under a stated model.

## Reproduce

Run from this directory with Python 3.10 or later. Both programs use only the standard library and compare their answers with [results.csv](results.csv).

```sh
python3 -ISB timing.py
python3 -ISB verify.py
```

The first program computes all 12 rows by exact Schur elimination and counting collisions. The second calculates displacements independently using integer complex determinants, checks every quantized reading at width 0.002, then solves the four schedules recursively. The [analysis plan](Plan.md) describes prior inspection of the physical pilot. No model outputs are needed for either calculation. The separate author audit of tool histories is excluded from this source package.

## Physical model

In dimensionless units, a base of mass 1.5 with damping 0.18 and stiffness 1.25 supports six independent spring-damper branches. Each cartridge has mass, damping and stiffness given by a row of `UNITS` in hundredths. Every assignment to the six mounts occurs once. Each setting adds 0.08 times the corresponding digit of one of five `PROFILES` to the mass on each mount and drives the base at one of three angular frequencies 0.9, 1.2 and 1.5. This gives 15 settings.

For harmonic motion with convention exp(iωt), let zⱼ = kⱼ + iωcⱼ and bⱼ = mⱼω² including the load. The branch displacement is zⱼX/(zⱼ − bⱼ). The base displacement X solves

```text
[1.25 + 0.18iω − 1.5ω² − Σⱼ bⱼzⱼ/(zⱼ − bⱼ)] X = 0.4 .
```

Round each component of X divided by the bin width to the nearest integer with ties to even. Each uncertain channel adds a constant integer from {−1, 0, 1} after rounding. A state specifies the full assignment and all offsets. All states receive equal weight. A terminal reading history earns one only when exactly one state remains. Ambiguous histories earn zero.

## Optimal observation schedules

For each remaining block, choose a subset of unused settings of the prescribed size before seeing any of its readings. Partition the current states by their joint readings, sum the optimal scores of the resulting groups and take the maximum over subsets. The terminal score is the singleton indicator. A fixed schedule considers all 455 triples. The same objective applies throughout.

| Unknown channels at width 0.002 | States | Fixed 3 | Early 1+2 | Late 2+1 | Sequential 1+1+1 |
|---|---:|---:|---:|---:|---:|
| None | 720 | 575 | 720 | 714 | 720 |
| Real | 2160 | 1721 | 2136 | 2142 | 2160 |
| Imaginary | 2160 | 1721 | 2142 | 2142 | 2160 |
| Both | 6480 | 5151 | 6203 | 6426 | 6480 |

With known calibration, early feedback matches sequential feedback and outperforms late feedback. With two unknown offsets the ordering reverses. At width 0.0005 all schedules tie. At width 0.005 with both offsets uncertain even the sequential policy resolves only 4,387 states. These optima refer to the specified array, quantizer and action set. They measure identifiability and do not measure any agent's success rate.

Released under the [MIT license](LICENSE).
