# Public plate study design

This post-hoc calculation follows an exploratory check of the fan geometry. The exploration suggested that many designs cannot distinguish both stiffnesses in a corner cell. This plan fixes a separate numerical sample before its evaluation. No measurements, model output or specimen data are used.

1. Count all subsets of six distinct scans from 32. Use exact segment intersections to count designs that omit a cell and designs that cover every cell but cross some cell only once. Also test whether each cell sees two distinct mode and direction combinations.
2. Evaluate 2,048 distinct subsets on the public uniform plate using a deterministic sample without replacement. Use the first eight bytes of SHA-256 of ASCII `plate-v1/` followed by the decimal counter starting at zero. Reject the incomplete upper residue class, reduce modulo 906,192 and skip earlier indices. Interpret indices as lexicographic combination ranks starting at zero.
3. Use the nominal squared pivot cutoff max(10⁻¹⁸, 10⁻¹² times the largest projected information diagonal). Report rank frequencies, worst marginal errors for numerically full-rank cases, and the number meeting the stated 0.004 cap at raw timing noise 10⁻⁸. Retain all sampled designs including failures.
4. Verify the numerical conclusions with separate calculations for geometry, eigenvalue sensitivities, drift treatment and matrix factorization. Assumptions apply only to the stated model. Sampled counts are descriptive. No claim is made about a hidden plate, global nonlinear identifiability or optimal agent behavior.
