# How early can one bit save a scan?

A simulated spectrometer must identify one of 32 spin rings. The instrument has 25 distinct settings. At most one detector reading can be replaced by any of 31 other symbols. The [physics and quantization model](experiments/campaign/manybody/README.md) specifies how to generate each ideal reading. We assume the same finite family and the same error model throughout.

**Every fixed five-scan panel can fail. With one reliable command bit after the first three scans, five scans suffice.** Sending that bit after only one or two scans is too early. The instrument and reader agree in advance on the opening, when the bit is sent and two possible final batches. The reader sees all initial responses. The final decoder retains every reading and setting. The bit measures only the return command. We charge neither the incoming detector stream nor computation to this limit. No second decision, variable message timing or variable suffix length is available.

## Try both branches

From the source root run `python3 -SB -m rockyscience tui`. Enter `design PQ05 feedback` to print two editable commands. Channel number is five times the momentum index plus the frequency bin. Each index ranges from 0 to 4. Readings range from 0 to 31.

The same ring is observed on channels 6, 11 and 16. The reader can ask for channels 5 and 12 by sending 0 or for channels 14 and 17 by sending 1. The first history is clean. The second has a substitution in its last position. The reader does not receive those labels.

~~~text
design PQ05 {"feedback":[{"q":1,"band":1,"code":5},{"q":2,"band":1,"code":10},{"q":3,"band":1,"code":20}],"menu":[[5,12],[14,17]]}
design PQ05 {"feedback":[{"q":1,"band":1,"code":5},{"q":2,"band":1,"code":10},{"q":3,"band":1,"code":11}],"menu":[[5,12],[14,17]]}
~~~

| First three codes | Compatible rings | Only usable bit | Last settings | Last codes |
|---|---|---:|---|---|
| 5, 10, 20 | 0, 2 | 0 | 5, 12 | 5, 9 |
| 5, 10, 11 | 0, 2, 7, 14, 15, 20 | 1 | 14, 17 | 11, 12 |

Append the last readings and omit the menu. Both paths identify ring 0.

~~~text
design PQ05 {"feedback":[{"q":1,"band":1,"code":5},{"q":2,"band":1,"code":10},{"q":3,"band":1,"code":20},{"q":1,"band":0,"code":5},{"q":2,"band":2,"code":9}]}
design PQ05 {"feedback":[{"q":1,"band":1,"code":5},{"q":2,"band":1,"code":10},{"q":3,"band":1,"code":11},{"q":2,"band":4,"code":11},{"q":3,"band":2,"code":12}]}
~~~

A ring survives when its ideal first readings differ from the reported readings in at most one position. Its remaining error allowance is one minus the number of differences. Each surviving ring then admits a Hamming ball in the final batch. For any two surviving rings their ideal final words must differ in **more positions than the sum of their remaining allowances**. Otherwise one possible final observation is consistent with both rings.

The command checks one supplied history. It accepts one through five hypothetical readings. The optional menu contains two different unordered sets, each using all remaining scans. Settings must be distinct on a path. Alternative branches may overlap each other.

* `identified` means only one ring survives. No additional evidence is needed. To verify the five-position protocol, the offline audit always finishes such histories using the first branch.
* `inconsistent` means no ring survives. Check the data and error assumptions.
* `continue` means at least one fixed final batch guarantees identification for this history. `safe_next` lists settings that occur in at least one valid batch. Use an entire `example_suffix` or `selected_suffix`. Mixing settings from different batches can break the guarantee.
* `unresolved` means no fixed remaining batch can guarantee identification. The best result with more feedback decisions can differ.
* `usable_bits` lists which supplied branches work. When both work the terminal chooses 0. If neither works, `command_bit` is null. Unrestricted alternatives can still exist.

## Exhaustive check

For each first batch, group all possible first replies by compatible rings and remaining error allowances. For each ambiguous reply, collect every unused suffix meeting the distance condition. The first batch works with unlimited choice if each collection is nonempty. Two menu entries suffice exactly when every collection includes at least one of them. The two batches are counted as an unordered pair. Different rules for breaking ties on the same pair contribute only once.

| First + last scans | First sets examined | Feasible with unrestricted choice | Feasible with one bit | Distinct pairs across these openings |
|---|---:|---:|---:|---:|
| 1 + 4 | 25 | 2 | 0 | 0 |
| 2 + 3 | 300 | 40 | 0 | 0 |
| 3 + 2 | 2,300 | 46 | 10 | 36 |
| 4 + 1 | 12,650 | 3 | 3 | 14 |
| Total | 15,275 | 91 | 13 | 50 |

For each of the 50 tables the terminal decoder is checked on 32 × (1 + 5 × 31) = 4,992 cases. The 249,600 checks cover all rings with either no error or one specified substitution. These are exhaustive tests of synthetic trajectories. They do not constitute independent sampled measurements or evidence of model-agent accuracy. The binary command and teaching interface were developed after the original six-scan evaluation.

Run from the package root with Python 3.10 or later. The scripts use only the standard library.

~~~sh
python3 -ISB experiments/campaign/manybody/commands.py
python3 -ISB experiments/campaign/manybody/binary_check.py .
python3 -ISB experiments/campaign/manybody/verify_choices.py
python3 -ISB experiments/campaign/manybody/menu_check.py .
python3 -ISB experiments/campaign/manybody/oracle_check.py .
~~~

The [primary enumeration](experiments/campaign/manybody/commands.py) solves the finite minimum hitting-set problem and verifies a witness for each feasible opening. It checks the [91-row table](experiments/campaign/manybody/commands.csv). An [independent enumeration](experiments/campaign/manybody/binary_check.py) uses real-space spectra and computes all counts up to two entries by intersecting admissible second choices. It compares with the CSV only after the search. [Decoding](experiments/campaign/manybody/verify_choices.py) separately builds the 50 binary menus from disjoint sets of failing histories and runs the public decoder. Two further checks cover late decisions and invalid histories. The unrestricted menu sizes above two have one full counting implementation with small exhaustive tests. The one-bit claim only requires exact counts for zero, one or two admissible entries.
