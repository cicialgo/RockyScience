# Magnet lab

Can six adaptive measurements identify two reversed bonds in a spin ring when a detector channel can be wrong? This synthetic experiment lets you choose a specimen, inject a fault, test your own scan sequence or decision tree, and compare it with a policy computed from the public physical law. Everything happens in memory. No credentials, saved measurements, network or model calls are needed.

## Start

With Python 3.10 or newer, run these commands from the repository root.

```sh
python3 -SB -m rockyscience.magnetlab
python3 -SB -m unittest discover -s tests -p 'test_magnetlab.py'
```

In the integrated workbench, use `python3 -m rockyscience tui` and enter `lab magnet`. Both interfaces support the following session.

```text
lab magnet
probe {"op":"verify","policy":[0,1,2,3,4,5]}
probe {"op":"design"}
probe {"op":"moments","pair":[2,6],"scan":3}
probe {"op":"walk","pair":[2,6],"fault":[3,1]}
guide
```

The first probe gives two different specimens and errors that a fixed six-scan sequence cannot distinguish. The second computes a feedback policy without consulting the specimen. The third displays the thermal pickup mean, variance, centered contrast and nominal digit. The fourth previews a trace without changing your readings. The example printed by `guide` is generated at runtime. It sets a fault at the first selected scan, steps through the policy, then checks the claim.

## Step through your own experiment

```text
lab magnet
acquire {"scan":"auto","pair":[2,6],"fault":[3,1]}
probe {"op":"state"}
probe {"op":"next"}
acquire {"scan":"auto"}
```

Repeat the last two commands until `stopped` is true. Then try the following commands.

```text
check {"pair":[2,6],"policy":"auto"}
replay
```

The integrated TUI also supports `submit` with the same JSON as `check`, then `receipt` and `replay` to regenerate every reading and recheck the submitted claim. The standalone command `replay` reproduces the measurements only.

- Set `pair` and `fault` on the first acquisition only. The default is pair [0,1] with no fault. Restart with `lab magnet` to change them. A fault [d,k] adds k modulo three to the digit on scan d, where k is 1 or 2. If d is never requested the fault has no effect. Use null for no fault.
- Select a scan with `acquire {"scan":3}`, or advance one step with `acquire {"policy":[0,1,2,3,4,5]}`. The sequence must match your prior choices. For a feedback tree, replace the list with its encoded string. `scan:"auto"` follows the computed tree.
- `probe {"op":"next","policy":"auto"}` follows your current readings. `probe {"op":"walk","policy":"auto"}` runs a separate preview from the start, defaulting to pair [0,1] and no fault. You can specify both fields in the preview.
- `probe {"op":"verify","policy":"auto"}` tests the policy across all 924 scenarios. Replace `"auto"` with a fixed list of 1–16 distinct scan IDs or a feedback tree. A longer fixed panel can be robust but exceed the six-scan budget. A successful claim requires both conditions and an observed path that ends exactly where the policy stops.

## Interpreting the model

There are eight spins sⱼ ∈ {−1,+1} on a ring. The two selected bonds are −0.53, the others 0.71. For scan d from 0 through 15 define

- hⱼ = 0.55 sin(1.7(d+1)(j+1)) + 0.30 cos(0.41(d+3)(2j+1)).
- kⱼ = cos(0.93(d+2)(j+3)).
- Each spin configuration has weight exp(Σⱼ sⱼ [Jⱼ sⱼ₊₁ + hⱼ]). Angles are in radians, indices wrap modulo eight, and thermal energy equals one.

The pickup is Σⱼ kⱼ sⱼ. Subtract the unweighted average of all 28 pair-specific thermal means at that scan from the chosen pair's mean. A centered mean at or below −0.32 reports 0. A value above 0.32 reports 2. Other values report 1.

A policy string has 364 characters. At index zero start with a hexadecimal scan ID from `0` through `f`, or a period to stop. At node n receiving digit b, advance to index 3n+1+b. Stop implicitly after the sixth observation. A reachable path must use distinct scan IDs.

The designer keeps two sets of possible bond pairs. One set is still consistent with every digit, while the other has already used its single discrepancy. For r remaining scans, every member of the first set requires room for at least 1+2r possible suffixes, and every member of the second set requires one. This necessary condition follows by extending early stops to depth r with unused scans. Each possible error time and nonzero shift then has a distinct first changed digit. A node has at most 3ʳ suffixes. The search prunes nodes exceeding that capacity, tries the least crowded worst branch first, and resolves the remaining choices recursively. No policy is stored in the source.

Verification independently replays each of 28 pairs without a fault and with each of 32 single-channel shifts. Every stopping trace must correspond to exactly one bond pair. Different fault scenarios may legitimately share a trace. The reported counts describe a finite enumeration, without assigning probabilities or measuring an agent's success.

## Python interface

```python
from rockyscience.magnetlab import MagnetLab, design, verify

lab = MagnetLab()
policy = design()
audit = verify(policy)
assert audit["worlds"] == 924 and audit["robust"] and audit["within_budget"]
sample = {"pair": [2, 6], "fault": [3, 1]}
lab.acquire({"policy": policy, **sample})
while not lab.probe({"op": "next", "policy": policy})["stopped"]:
    lab.acquire({"policy": policy})
assert lab.check({"pair": sample["pair"], "policy": policy})["pass"]
```

The example runs from the root of this repository.

The auto procedure uses sequential feedback. Across 924 scenarios it stops after 4, 5 or 6 scans in 254, 512 or 158 cases. The [batch study](../../experiments/schedules/README.md) constructs separate witnesses with different tie-breaking rules. The 56, 648 and 220 counts there refer to the schedule that chooses two scans before receiving feedback. All guarantee identification with at most six readings.
