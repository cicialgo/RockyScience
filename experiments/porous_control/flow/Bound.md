# A necessary nonlinearity for grouped flow control

**Claim.** In PF01, fix any admissible drag vector. If the applied pressures are affine functions of the load x when y = 0, the largest absolute group error across x = −1, 0, 1 exceeds 0.00059. This lower bound holds even with exact knowledge of the medium, arbitrary dependence on y elsewhere and no actuator box constraints. The operating tolerance is 0.00015.

## Setup

For 24 cyclic sites j and 12 pairs i, write
```
F_j(u) = a_j u_j + b_j |u_j| u_j + 0.45 (2u_j − u_(j−1) − u_(j+1)).
```
Here 0.9 ≤ a_j ≤ 1.3 and 0.24 ≤ b_j ≤ 0.48. At y = 0 each steady velocity solves F(u) = p with equal pressure on the two members of each pair. F is the gradient of a coercive strictly convex function, the sum of a_j u_j²/2 + b_j |u_j|³/3 and 0.45 times the squared neighbor differences divided by two. Subtracting p·u gives a unique minimizer.

Write B_i for the arithmetic mean of the two components in pair i and s_i = 0.18 sin(πi/6). Suppose all three solutions satisfy |B_i u(x) − 1 − x s_i| ≤ ε with ε = 0.00059.

## Positivity is a consequence of paired pressure

In each solution, pair means lie between m = 1 − 0.18 − ε and M = 1 + 0.18 + ε. Write L for the smallest component and U for the largest. If L ≤ 0 its mate V is at least 2m − L, hence positive. Also U ≤ 2M − L. In the difference F_mate − F_min the local terms are strictly positive. The two members share one edge. The contribution of the diffusion terms is therefore at least
```
0.45 [3(V − L) + L − U] ≥ 0.45 [6m − 2M − 4L] > 0.
```
This contradicts equal pair pressures. All three solutions have positive components.

## Midpoint deficit

Let z be the mean of the two endpoint solutions, d their half-difference (positive endpoint minus negative endpoint, divided by two), and w the solution at x = 0. Pressure affinity and positivity imply
```
F(w) − F(z) = b d²
[diag(a + b(w + z)) + 0.45 L_ring] (w − z) = b d² .
```
Products on the right are componentwise. The cyclic Laplacian L_ring has stencil (−1, 2, −1). A negative minimum of w − z would give a strictly negative component on the left, which is impossible. Hence w − z is componentwise nonnegative.

Pair means of both w and z lie in [1 − ε,1 + ε]. Positivity gives w_j + z_j ≤ 4(1 + ε). Summing the linear identity cancels the diffusion terms, and the pairwise upper bound gives
```
Σ b_j d_j² ≤ [1.3 + 0.48 × 4(1 + ε)] × 48 ε = 0.091222480896.
```
On the other hand |B_i d − s_i| ≤ ε. The sum of squares of two numbers is at least twice their squared mean, and (B_i d)² ≥ s_i² − 2|s_i|ε. Using Σ sin²(πi/6) = 6 over i = 0,...,11 and Σ |s_i| ≤ 12 × 0.18 gives
```
Σ b_j d_j² ≥ 0.48 [6 × 0.18² − 2 × 12 × 0.18 ε] = 0.092088576.
```
The lower bound exceeds the upper bound by 0.000866095104. This proves the claim. Only pressure midpoint equality was used. At the three tested loads, x³ equals x. Consequently even a cubic with all pure x² coefficients zero cannot pass. The argument does not prove that degree three is necessary.

## A necessary positive quadratic coefficient

Now set ε = 0.00015 and allow nonlinear pressure. For any actuator vector v write p_(2i) = p_(2i+1) = 0.6 v_i + 0.2 (v_(i−1) + v_(i+1)) with cyclic i. Suppose v is a polynomial of total degree at most three in x,y. At y = 0, let c_i be the x² coefficient of actuator i. Define δ = max(0, max_i c_i). Since x³ and x agree at the three loads, the pressure midpoint difference
```
Δp = [p(+1) + p(−1)]/2 − p(0)
```
is the actuator mixing map applied to c, and every component is bounded above by δ. Write A for the linear matrix in the midpoint identity. Its row sums r_j = a_j + b_j (w_j + z_j) are between r_min = 0.9 and r_max = 1.3 + 4 × 0.48 (1 + ε). The previous positivity argument still holds. We have
```
A (w − z) = b d² − Δp.
```
Therefore A applied to w − z + (δ/r_min) 1 is componentwise nonnegative. The same minimum principle implies w − z ≥ −(δ/r_min) 1. Summing the midpoint equation gives
```
Σ b_j d_j²
 = Σ r_j (w_j − z_j) + Σ Δp_j
 ≤ r_max × 48ε + 24 (r_max − r_min) δ/r_min + 24δ
 = r_max × 48ε + 24 r_max δ/r_min.
```
The middle inequality uses (r_j − r_max) ≤ 0 times the lower bound on w_j − z_j. At this tolerance the earlier energy lower bound is 0.09300096 and r_max × 48ε is 0.0231860736. Rearrangement gives
```
max_i c_i = δ ≥ 1022679/1257925000 = 0.000812988850686646... .
```
Equality of max_i c_i and δ follows because the right-hand side is positive. The bound is necessary, with no claim of tightness. It applies to the pure x² term, since terms containing y vanish on this slice.

[bound.py](bound.py) evaluates the rational inequalities for the operating tolerance and for the stated lower bound. The proof above supplies the analytic steps. No formal proof assistant or private measurements are used.
