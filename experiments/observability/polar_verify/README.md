# The repeated labels in a ten-frame Pauli cover

## Claim

A frame of three qubits consists of the seven nonidentity labels in a maximal
commuting Pauli group, with scalar phases ignored. In any list of ten frames
covering all 63 nonidentity labels, exactly seven labels occur twice. All
others occur once. The seven repeated labels form a frame themselves.

No assumption about the generator order, detector assignments or data is
needed. The proof also allows repeated frames. The repeated frame can be absent
from the list, as the census below confirms.
It is possible to remove one frame and obtain a partition precisely when
the repeated frame belongs to the list.

## Proof by counting incidences

Represent labels by vectors in the six-dimensional binary space V. At each
qubit the two bits (x,z) encode I, X, Z and Y as 00, 10, 01 and 11. Two
labels commute exactly when their symplectic pairing vanishes,

    [p,q] = x_p · z_q + z_p · x_q   (mod 2).

This follows because each site with different nonidentity factors contributes
one anticommutation. The pairing is alternating and nondegenerate. For
example, pairing with the individual coordinate vectors tests every bit.
A totally isotropic subspace L lies in its orthogonal complement, so
dim L ≤ 3. If its dimension is smaller than 3, any vector in L⊥ outside L
extends it. Thus maximality gives dimension 3 and L = L⊥. A frame is
L with zero removed.

For a nonzero vector p let n(p) be the number of input frames containing p,
and put e(p) = n(p) − 1. By coverage e is nonnegative and its sum is
10 · 7 − 63 = 7. Write H for p⊥ with zero removed. This set has 31 points.
Each input frame containing p lies entirely in H. Every other frame meets H
in precisely three points. Indeed, the pairing with p restricts to a
nonzero linear functional on its three-dimensional subspace because L = L⊥.

Count incidences of H with the ten frames, first by point and then by frame.

    31 + Σ_{q in H} e(q) = 7 n(p) + 3 (10 − n(p)).
         Σ_{q in H} e(q) = 3 + 4 e(p) ≤ 7.

The inequality follows from nonnegativity and the total excess. Hence each
e(p) is either 0 or 1. Their sum forces exactly seven repeated labels.
For any one of those seven, equality holds, so H contains every repeated
label. The seven labels therefore commute pairwise. Their span is totally
isotropic and has dimension at most 3. It also has at least seven nonzero
vectors, so its dimension is at least 3. All its nonzero vectors are already
accounted for. This proves the claim.

The same calculation works for n ≥ 1 qubits. Put Q = 2ⁿ. A cover by Q+2
frames has excess Q−1. Each frame contributes either Q−1 or Q/2−1 points
to a nonzero vector's orthogonal hyperplane, which has Q²/2−1 nonzero
points. The excess inside is (Q/2)n(p)−1. It reaches Q−1 exactly at
multiplicity two. The preceding argument yields a repeated frame of Q−1
labels.

## Consequence for a calibrated detector

Suppose each log response for label p is an unknown log magnitude plus a
known three-bit mask dotted with the unknown log visibilities. Use independent
unit-variance errors in these log responses. Eliminating the magnitude of a
single label centers its mask rows. For a singleton the centered row is zero.
For a repeated label whose masks differ by the ordinary signed integer
vector d, the two centered rows are d/2 and −d/2. The information
for the three log visibilities after eliminating all magnitudes is therefore

    G = M/2,       M = Σ d dᵀ over the seven repeated labels.

For a full cover the complete log Jacobian has rank 63 + rank M. Coverage
alone cannot certify the visibility parameters. When det M > 0 their
covariance block is 2 M⁻¹. A bound of 1.4 on the square root of its trace
can be checked with integers by testing 50 tr(adj M) ≤ 49 det M. This
noise model is a local analysis assumption. Joint finite-shot Pauli
estimates can have correlations.

## Recompute the finite checks

Run `python3 -ISB verify.py` in this directory using Python 3.9 or newer.
The script uses the standard library, takes no data files and writes to
standard output. It enumerates commuting independent triples and separately
enumerates seven-point commuting cliques, then compares the two sets. It checks
all 63 × 135 point–frame intersections. Of the 8,505 intersections, 7,560
have size three and 945 have size seven. The only compatible pairs of point
multiplicity and hyperplane excess are (1,3) and (2,7).

The proof establishes the statement for all covers without enumerating
ten-frame subsets. The program above checks only its finite ingredients for three qubits.

## Separate census of distinct ten-frame sets

Run `python3 -ISB census.py` in the same directory. This second program
uses only the preceding geometry code and the standard library. It prints
the aggregate results in [census.json](census.json), without listing any
individual measurement plan. It counts unordered choices of ten distinct
frames from the fixed 135-frame catalog. It imposes neither a prior on states
nor a distribution over adaptive policies.

### Reduction to one repeated frame

Fix F to the frame of the seven nonzero labels with z = 0. Partition the
remaining 56 labels into nonempty blocks obtained by removing F from
individual frames. For any frame other than F the possible block sizes are
4, 6 and 7, since the two subspaces can intersect in dimension 2, 1 or 0.
The search branches on the frame covering the smallest uncovered exterior
label. It forbids reuse of exterior labels and a third occurrence of any
interior label. This generates each possible exterior partition once,
retaining the frame identities.

An exterior partition that extends to a ten-frame cover must use nine or
ten frames, since only F can have an empty exterior. With nine, the only
remaining option is to add F, so each interior point must already occur
once. With ten, each interior point must already occur twice. These tests
are sufficient and necessary. The resulting 952 sets comprise 896 with F
present and 56 with F absent.

For each possible repeated frame F′ with ordered binary basis v₁,v₂,v₃,
choose partners wᵢ successively so that [wᵢ,vⱼ] = δᵢⱼ and [wᵢ,wⱼ] = 0
for earlier partners. The constraints are independent by nondegeneracy,
since the v vectors and chosen partners are linearly independent. Mapping
the x axes to vᵢ and the z axes to wᵢ gives a symplectic bijection taking F
to F′. The program verifies preservation of every pairwise commutation
relation and checks that the map permutes all frames. Each fixed map sends
the complete set of 952 source covers bijectively to the covers repeating
F′. Different targets are disjoint because the repeated frame is unique.

### Detector convention and exact counts

Each label has integer index x+8z for three-bit masks x and z. Enumerate
the lexicographically least increasing basis triple of each frame and sort
the triples. At zero-based index i cyclically shift the ordered triple left
by i mod 3 to obtain (u,v,w). The first detector uses u XOR v for odd i,
otherwise u. The second uses v XOR w if i is divisible by 5, otherwise v.
The third uses w. A mask selects the detector generators whose XOR gives
the label. For transported frames all masks are recomputed in this fixed
wiring. Their differences enter M over the integers. Abstract commutation
symmetry alone would give incorrect precision counts.

| Repeated frame | Covers | Gain rank 0 | Rank 1 | Rank 2 | Rank 3 | Precision met | At equality |
|---|---:|---:|---:|---:|---:|---:|---:|
| Present | 120,960 | 7 | 461 | 10,744 | 109,748 | 13,799 | 45 |
| Absent | 7,560 | 1 | 37 | 842 | 6,680 | 660 | 3 |
| Total | 128,520 | 8 | 498 | 11,586 | 116,428 | 14,459 | 48 |

Rank three means full rank 66 including the state. The precision column
requires full rank and includes the cases of exact equality at 1.4. These
counts characterize the specified design space and noise model. They do
not measure the success of any solver.
