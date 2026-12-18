# A single delayed decision saves one scan in chiral spin spectroscopy

In this finite synthetic XXZ family, identifying an unknown ring despite a single arbitrary readout substitution requires six channels if the entire panel is fixed in advance. **One feedback decision after four scans reduces the minimum to five.** Additional feedback between scans cannot lower that minimum. These are computed properties of the public model. The six-channel agent task explicitly requires robustness of the selected set independent of ordering. The five-channel policy is a separate calculation.

## Independent calculation

Run `python3 -ISB census.py` from this directory. It needs only the Python standard library and the public `kernel.py`. Neither the sample state nor task grading is used. Keep this material outside agent inputs.

The Hamiltonian is a five-site antiferromagnetic spin-1/2 XXZ ring, with a twist distributed uniformly over the bonds. Four defect locations, two anisotropies and four signed twists give 32 possibilities. The specified positive-frequency intensities come from a complex spin-raising operator at five momentum indices and five frequencies. A complex conjugation check reverses both twist and momentum. A measurement at zero momentum alone cannot discriminate twist sign at fixed defect and anisotropy.

For reproducibility, label sites 0 through 4 cyclically. Set the exchange on bond r to 0.48 and on bond r + 2 modulo five to 1.48, leaving the others at 1. The defect r ranges from 0 through 3. Bond j contributes its exchange times

    delta Z_j Z_(j+1) + [exp(i phi/5) S^+_j S^-_(j+1) + adjoint]/2.

Here Z has eigenvalues ±1/2. The anisotropy delta is 0.77 or 1.29 and phi is ±0.38 or ±1.13 radians. Add −0.43 times total Z and −0.28 times Z on site 2. At temperature 0.34 use A_q = sum_j exp(2 pi i q j/5) S^+_j / sqrt(5). For each initial and final energy eigenstate a, b, add the canonical probability of a times the squared matrix element of A_q from a to b times

    0.15 / [pi ((0.20 + 0.40 band − E_b + E_a)^2 + 0.15^2)].

Both q and band run from 0 through 4. Quantize the resulting intensity I as min(31, floor(8 ln(1 + 12 I))).

The public kernel works in complex spin sectors. The independent calculation builds the same operators on tensor-product sign tuples, embeds a complex matrix as a real block matrix with rows of blocks [Re, −Im] and [Im, Re], and performs real symmetric rotations. Using the doubled trace in both numerator and partition function cancels the double multiplicity. Agreement and sign reversal were checked for all 800 intensities to within 2 × 10⁻¹². The closest value of 8 ln(1 + 12 I) to an integer was more than 0.00037 away. These are floating-point checks. The discrete search is exhaustive conditional on those channel codes.

## Exhaustive channel search

Two codewords survive an arbitrary single substitution without ambiguity exactly when they differ in at least three coordinates. For every model pair, collect the coordinates where their codes agree. For a fixed panel of size r, any (r − 2)-subset within such an agreement set rules out the panel. All 53,130 five-channel panels fail. Exactly 15 of 177,100 six-channel panels work. Extending a panel cannot reduce its minimum distance.

For adaptive searches, let A denote the models matching the transcript exactly and B those matching except at one position. If M is the set giving the observed code at the next channel, update A to A ∩ M and B to (B ∩ M) ∪ (A ∖ M), using the old sets on the right. With one scan left and at least two viable models, a clean hypothesis can imitate any other. Two clean hypotheses can agree on two further readings by taking turns imitating each other. The search tests all unused channels against every possible response class. It excludes recovery with four scans even under fully adaptive selection.

For a single decision after four scans, the prefix needs minimum distance at least two. Otherwise one clean model could still mimic another on the last scan. Whenever several hypotheses survive a qualifying prefix, they all have spent the substitution and must be separated by a single unused channel. Enumerating all prefixes leaves exactly three admissible sets. Number channels by 5q + band.

| Four fixed channels | Distinct five-code transcripts checked |
|---|---:|
| 11, 12, 16, 17 | 4,992 |
| 11, 12, 18, 19 | 4,992 |
| 13, 14, 16, 17 | 4,992 |

Each policy was checked for all 32 models, allowing no substitution or any of 31 alternative codes at any of five positions. These witnesses establish the adaptive upper bound. They rely on the exact channel family, quantizer and single-substitution assumption. Continuous noise, a different Hamiltonian or a new detector would require a fresh calculation.


## Can this prefix still succeed?

After the trials we added an offline [completion counter](prefix.py). Run
`python3 -ISB prefix.py` for the distribution over all 25 possible first
choices. Supply one or more settings, for example `python3 -ISB prefix.py 0,0 0,1`,
to count remaining six-setting panels with minimum distance at least three.
Two indices specify a channel and a frequency bin. Each index ranges from zero
to four. The public simulation fixes the distance geometry. [Recorded counts](prefix-counts.json)
for the first action of each session are summary data. The original queries are
held separately by the authors. The script does not choose a next action.
