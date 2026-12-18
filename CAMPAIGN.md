# Four measurement design experiments

Start the terminal with `python3 -SB -m rockyscience tui`. Each line below runs on its own. A bare instrument ID after `design` prints a sample command and a diagnostic. Add `help` for the argument ranges. These experiments use public hypothetical inputs. No command spends an observation or submits an answer.

## Quantum spin ring

Compare the number of distinct spectra after one and two readings. In the forward call, change the last argument from 0.15 to 0.3 to broaden the spectral lines.

```text
design PQ05
design PQ05 help
design PQ05 {"queries":[{"q":0,"band":0},{"q":2,"band":3}]}
design PQ05 {"forward":[[1,1,1],1,0.5,[0,0,0],0.4,0.1,0,[0.2,0.6],0.15]}
```

## Impedance sheet

Check how a second source affects the local sensitivity rank. The forward call drives port 0 on a uniform sheet. Each complex voltage or derivative is a pair `[real,imaginary]`. Dissipated power matrices are real. JSON keys for the heated patches are strings.

```text
design PI05
design PI05 help
design PI05 {"queries":[{"port":0,"w":0.4},{"port":7,"w":1.5}]}
design PI05 {"forward":[[1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],[0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35,0.35],0.4,[0],false,[0]]}
```

## Polarized film

See how many optical stacks can produce a common signature under stable gain. For a hypothetical film order, add the reflected fraction to the first Stokes component. Their sum should be one to rounding precision.

```text
design PW05
design PW05 help
design PW05 {"queries":[{"channel":3},{"channel":12}]}
design PW05 {"forward":[[0,1,2,3,4],437,0,2]}
```

## Elastic collisions

Compare two chronological snapshots with the first alone. The simulator returns each position and velocity as an exact `[numerator,denominator]` pair. Change the final shift within the returned cell. The sequence of collisions and terminal velocities stay fixed there.

```text
design PD05
design PD05 help
design PD05 {"queries":[{"time":10,"end":0},{"time":80,"end":1}]}
design PD05 {"forward":[[1,2,3,5],112,0,[1,2]]}
```

Use one JSON object per line with either `queries` or `forward`. Settings are limited to 16 KiB. These four instruments return at most 64 KiB of forward JSON per call. Split a large sheet gradient into individual drives. For heat matrices, keep the same drives and split the requested patches to preserve the off-diagonal terms.
