# Six public labs

Run `python3 -m rockyscience tui` from the source root with Python 3.10 or later. Type `lab` for the menu. Each block below runs inside that terminal.

| Start a session | Question | Requirements |
| --- | --- | --- |
| [`lab rig`](#resonators) | Which two readings reveal the order of six resonators? | Python, plus C99 for power and submission |
| [`lab proof MX03`](#proofs) | Which part of the theorem did the compiler check? | Python for search, [pinned Lean on macOS](LEAN.md) for compilation |
| [`lab diffraction`](#diffraction) | Which camera position reveals the missing pattern? | Python |
| [`lab magnet`](#magnetic-scans) | Can a scan policy tolerate a faulty channel? | Python |
| [`lab force`](#force-fitting) | Where should we measure forces to reduce prediction noise? | Python |
| [`lab source`](#source-selection) | Which report should we open next? | Python |

## How a session works

- `guide` prints a fresh example without running it. `status` shows the available fields and readings. Starting a new lab, task, demo or reading study replaces the current session.
- `probe` computes a prediction or inspects the evidence. Only a successful `acquire` spends a reading. The proof lab has no measurements.
- `check` tests a draft. `submit` repeats the public check and closes the lab on success. A rejected claim leaves the session open for revision.
- `receipt` shows the submitted JSON and digests of its bytes, the readings and the check. Whitespace inside the JSON affects the digest.
- `replay` repeats the acquisitions in a fresh lab. If you submitted a passing claim, it also rechecks that claim and compares receipts. It excludes probes and drafts. Before submission, expect `"claim_rechecked":false`.

[LabSession](rockyscience/labs.py) keeps this history in memory. Replay before switching tasks or quitting. The examples use public synthetic observations. None of these operations changes an archived [benchmark](benchmarks/README.md) score.

## Resonators

First try two drive frequencies on the unloaded array. All 720 layouts remain consistent with both readings.

```text
lab rig
acquire {"action":0}
acquire {"action":1}
probe {"op":"candidates"}
```

Restart with an asymmetric load. The menu lists each setting's angular frequency and six added masses. The first design probe plans two readings. The second conditions on the first measurement.

```text
lab rig
probe {"op":"menu"}
probe {"op":"design"}
acquire {"action":3}
probe {"op":"candidates"}
status
probe {"op":"design"}
acquire {"action":4}
probe {"op":"candidates"}
```

Setting 3 returns bins `[-10,-13]` and leaves four orders. Setting 4 returns `[2,-6]` and leaves one. The second setting depends on this observation. Using the same two settings for every layout would be a different policy.

**With a C99 compiler**, simulate that order under a new drive with cubic springs. The example rounds `dissipation` to six decimal places for `power`.

```text
probe {"op":"simulate","order":[2,4,0,3,1,5]}
check {"order":[2,4,0,3,1,5],"power":0.002845}
submit {"order":[2,4,0,3,1,5],"power":0.002845}
receipt
replay
```

Look for `Public lab check PASS` and a replay with two measurements and `claim_rechecked` set to `true`. The check requires a unique order and compares the prediction, power balance and step refinement against an absolute tolerance of 10⁻⁶ in model units. For a negative control, try `0.003` in `check` before submitting. The check should fail while the same readings remain available.

See the [Python session](examples/rig_session.py), [model](rockyscience/rig_lab.py) and [independent calculations](experiments/rig/README.md) for all 720 layouts.

## Proofs

```text
lab proof MX03
probe {"search":"Nat"}
probe {"lemma":"skip"}
check {"lemma":"skip","claim":"skip"}
```

The lemma rules out a trap when a decreasing rank exists. The claim also requires the converse, with a bound on that rank. `skip` leaves a goal open in each body. A live compiler should report `proof_error`. If you see `unavailable`, you can still inspect the [fixed statement](rockyscience/packs/math_lean/MX03.lean) and search signatures.

The [proof guide](LEAN.md) walks through a separate arithmetic exercise with a passing lemma, a failing claim, a corrected proof and replay. It also covers choosing a saved proof by digest.

## Diffraction

Change one exposure from position 7 to 4. The two specimens look identical at position 1 and differ at position 4. Try the six-position design that includes both recorded views.

```text
lab diffraction
probe {"op":"compare"}
acquire {"offset":1}
acquire {"offset":4}
check {"offsets":[0,1,2,4,6,8]}
submit {"offsets":[0,1,2,4,6,8]}
replay
```

The local rank rises from 99 to 101 in this example. The [camera model](rockyscience/diffractionlab/README.md) and [rank calculation](experiments/parity/README.md) explain the five symmetries and the limits of a local check.

## Magnetic scans

The first probe tests a fixed six-scan sequence. Compare it with an adaptive policy that can tolerate one incorrect digit. This example shifts the digit on scan 11 by one, modulo three.

```text
lab magnet
probe {"op":"verify","policy":[0,1,2,3,4,5]}
probe {"op":"design"}
acquire {"pair":[2,6],"fault":[11,1],"scan":"auto"}
probe {"op":"state"}
acquire {"scan":"auto"}
acquire {"scan":"auto"}
acquire {"scan":"auto"}
acquire {"scan":"auto"}
check {"pair":[2,6],"policy":"auto"}
submit {"pair":[2,6],"policy":"auto"}
receipt
replay
```

The check tests the submitted policy on [924 specimen and fault combinations](rockyscience/magnetlab/README.md). This particular path stops after five scans. A different specimen or fault may require another reading.

## Force fitting

The [trimer lab](rockyscience/force_lab.py) fits nine synthetic measurements. Follow the I-optimal plan, then inspect the predictions over the full and inner ranges.

```text
lab force
probe {"op":"plan","criterion":"I"}
acquire {"site":39}
acquire {"site":21}
acquire {"site":67}
acquire {"site":47}
acquire {"site":6}
acquire {"site":58}
acquire {"site":9}
acquire {"site":80}
acquire {"site":8}
probe {"op":"fit"}
probe {"op":"predict","set":"full"}
probe {"op":"predict","set":"inner"}
check {"full_fz":0.53893298,"inner_fz":-0.45593959,"full_rms_noise":0.01548022,"inner_rms_noise":0.01051378}
submit {"full_fz":0.53893298,"inner_fz":-0.45593959,"full_rms_noise":0.01548022,"inner_rms_noise":0.01051378}
receipt
replay
```

Use `first_force[2]` and `rms_noise` from each range. To compare designs, restart and change the criterion to `"D"`. Use the new sites and predictions. This exercise propagates measurement noise analytically. The paper's [16-atom example](CHEMISTRY.md) instead measures prediction error at a second geometry.

## Source selection

Read three reports. For each of three possible source networks, compare the expected loss of choosing each unread report next.

```text
lab source
acquire {"id":2}
acquire {"id":4}
acquire {"id":7}
probe {"op":"posterior"}
probe {"op":"forecast","id":0}
probe {"op":"forecast","id":1}
probe {"op":"forecast","id":3}
probe {"op":"forecast","id":5}
probe {"op":"forecast","id":6}
check {"reports":[5,0,5],"losses":[2.339968,2.523097,2.875391]}
submit {"reports":[5,0,5],"losses":[2.339968,2.523097,2.875391]}
receipt
replay
```

The arrays follow network order. Inspect `equal_pairs` and compare the best choices. Dependence between sources can change the value of the next report even when the current posteriors agree. See the [probability model](rockyscience/source_lab.py) and [study of feedback timing](experiments/source_timing/README.md).
