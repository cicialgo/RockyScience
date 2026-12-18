# Choosing ten measurement frames for three qubits

A full set of 63 non-identity Pauli observables does not by itself calibrate three unknown detector visibilities. The ten selected commuting frames contain 70 slots. Seven extra observations can identify the visibilities only when their detector assignments differ in sufficiently independent directions.

Run `python3 -ISB frame_space.py` with Python 3.10 or later and compare the printed JSON with counts.json. The calculation uses the published frame order and detector wiring, no specimen and no user submissions. The sibling polar_verify directory has a second implementation.

## Why the enumeration is exhaustive

Encode each Pauli label up to phase as a nonzero six-bit vector. A frame is the seven nonzero elements of a maximal isotropic subspace under the binary symplectic form. For a full cover by ten distinct frames put e(p) = multiplicity(p) − 1. All e are nonnegative and sum to seven. The 31 nonzero labels commuting with p receive 7 slots from each frame containing p and 3 from every other frame. Their excess is therefore 3 + 4e(p), at most seven. Thus each repeated label occurs exactly twice. All seven repeated labels commute with every repeated label. They span a totally isotropic space of dimension at most three, hence form one complete frame F.

Fix F. Recursively partition the 56 labels outside F, choosing an uncovered label with fewest possible incident frames. Each branch fixes its unique frame and removes other frames with overlapping outside labels. Track multiplicities inside F up to two. At a leaf, either ten frames already double F or nine cover it once and F itself must be added. These cases are disjoint. Each has a unique path because each uncovered outside label belongs to exactly one selected frame. A symplectic change of basis carries this list to each of the 135 choices of F. Reapply the destination wiring after each change of basis.

## Precision criterion

For nonzero expectations and positive visibility, the log magnitude for label p has an unknown intercept and a three-bit visibility row. With independent unit variance in these logs, subtracting the two rows for a repeated label gives a visibility contrast d of noise variance two. The information after eliminating all intercepts is M/2 with M = Σ ddᵀ over the seven repeats. The joint rank is 66 exactly when det(M) > 0. The root of the **sum** of the three gain variances is at most 1.4 exactly when 50 tr(adj M) ≤ 49 det(M). The integer comparison includes equality. This is the specified local precision model, with no claim about finite-shot quantum covariance.

| Filter on unordered ten-frame sets | Count |
|---|---:|
| All | 393,812,684,240,976 |
| Cover every label (single_cover in the output) | 128,520 |
| Full joint rank | 116,428 |
| Meet the precision bound | 14,459 |

Each F yields 952 covers. In 120,960 covers F belongs to the chosen set. Searching only for a disjoint nine-frame partition plus one frame would miss 7,560 covers including 660 meeting the bound. The counts describe the space of experimental designs and do not estimate a model's success rate.
