/- Proof kernel for the pressure-curvature obstruction on a porous ring.
   An arbitrary linearly ordered commutative ring suffices after rescaling.
   Velocity scale 10^5, pressure scale 10^12. No division or rounding. -/
set_option autoImplicit false
open Lean.Grind Std
namespace Porous
variable {R : Type} [CommRing R] [LE R] [LT R] [LawfulOrderLT R] [IsLinearOrder R] [OrderedRing R]

/-- At a nonpositive candidate minimum l with mate v, local friction at v
   is at least that at l. The two outer neighbors are y and z.
   Lower pair-sum bound 2*(100000-18000-59). -/
theorem positive_min {l v y z fv fl : R}
    (hs : 163882 ≤ l+v) (hy : l ≤ y) (hz : z ≤ 236118-l)
    (hdrag : l ≤ 0 → fl ≤ fv)
    (hp : fv + 4500000*(2*v-l-z) = fl + 4500000*(2*l-v-y)) :
    0 < l := by
  grind

/-- At a positive solution, the center-to-midpoint pressure identity.
   U,V are the transformed neighbor sums at the two endpoints and W at center. -/
theorem secant {z d w a b U V W dp lap : R}
    (hl : 2*lap = 2*W - U - V)
    (hp : 2*dp = (a*(z+d)+b*(z+d)^2+4500000*U) +
        (a*(z-d)+b*(z-d)^2+4500000*V) - 2*(a*w+b*w^2+4500000*W)) :
    (a+b*(w+z))*(w-z)+4500000*lap+dp = b*(d*d) := by
  grind

/-- The row multiplier after the midpoint reduction. -/
theorem row_bounds {a b w z E : R} 
    (ha : 9000000 ≤ a) (hA : a ≤ 13000000) (hb : 24 ≤ b) (hB : b ≤ 48)
    (hw : 0 ≤ w) (hz : 0 ≤ z) (hw' : w ≤ 200000+2*E) (hz' : z ≤ 200000+2*E) :
    9000000 ≤ a+b*(w+z) ∧ a+b*(w+z) ≤ 13000000+48*(400000+4*E) := by
  have t := OrderedRing.mul_le_mul_of_nonneg_right hB (show 0 ≤ w+z by grind)
  have u := OrderedRing.mul_le_mul_of_nonneg_right hb (show 0 ≤ w+z by grind)
  grind

/-- h is center velocity minus midpoint velocity. d is half the endpoint
   difference. lap is the cyclic Laplacian of h. dp is pressure midpoint
   minus pressure at center. r is the secant row multiplier. -/
structure Cell (R : Type) where
  h : R
  d : R
  lap : R
  dp : R
  r : R
  b : R

structure Row (c : Cell R) (cap gap : R) : Prop where
  lo : 9000000 ≤ c.r
  hi : c.r ≤ cap
  friction : 24 ≤ c.b
  curvature : c.dp ≤ gap
  balance : c.r*c.h + 4500000*c.lap + c.dp = c.b*(c.d*c.d)

theorem friction_lower {c : Cell R} {cap gap : R} (H : Row c cap gap) :
    24*(c.d*c.d) ≤ c.b*(c.d*c.d) := by
  have hd := OrderedRing.sq_nonneg (a:=c.d)
  exact OrderedRing.mul_le_mul_of_nonneg_right H.friction (by grind)

/-- Discrete minimum principle applied to a minimum site. -/
theorem minimum_principle {m : Cell R} {cap gap : R}
    (H : Row m cap gap) (hm : m.lap ≤ 0) (hg : 0 ≤ gap) : 0 ≤ 9000000*m.h + gap := by
  have h := H.balance
  have hp := H.curvature
  have hq := friction_lower H
  have hd := OrderedRing.sq_nonneg (a:=m.d)
  by_cases hneg : m.h ≤ 0
  · have hmin := OrderedRing.mul_le_mul_of_nonpos_right H.lo hneg
    grind
  · grind

theorem cell_bound {c : Cell R} {cap gap : R} (H : Row c cap gap)
    (hg : 0 ≤ gap) (hh : 0 ≤ 9000000*c.h + gap) :
    9000000*24*(c.d*c.d) ≤ cap*(9000000*c.h+gap) + 9000000*4500000*c.lap := by
  have h1 := OrderedRing.mul_le_mul_of_nonneg_right H.hi hh
  have h2 := OrderedRing.mul_le_mul_of_nonpos_right H.lo (show -gap ≤ 0 by grind)
  have h3 := friction_lower H
  have h4 := H.curvature
  have h5 := H.balance
  grind

structure Pair (R : Type) where
  left : Cell R
  right : Cell R
  slope : R

/-- Center means and the midpoint of the endpoint means each have
   normalized error at most E. The half-difference has the same bound. -/
structure Fit (p : Pair R) (E gap cap low : R) : Prop where
  lhs : Row p.left cap gap
  rhs : Row p.right cap gap
  minL : low ≤ p.left.h
  minR : low ≤ p.right.h
  center : p.left.h+p.right.h ≤ 4*E
  endpointL : -2*E ≤ p.left.d+p.right.d-2*p.slope
  endpointR : p.left.d+p.right.d-2*p.slope ≤ 2*E
  slopeL : -18000 ≤ p.slope
  slopeR : p.slope ≤ 18000

theorem slope_bound {E s x y : R} (hn : 0 ≤ E)
    (hs : -18000 ≤ s) (ht : s ≤ 18000)
    (h1 : -2*E ≤ x+y-2*s) (h2 : x+y-2*s ≤ 2*E) :
    2*(s*s) - 72000*E ≤ x*x+y*y := by
  have hx := OrderedRing.sq_nonneg (a:=x-s)
  have hy := OrderedRing.sq_nonneg (a:=y-s)
  by_cases hz : 0 ≤ s
  · have h := OrderedRing.mul_le_mul_of_nonneg_left h1 hz
    have h' := OrderedRing.mul_le_mul_of_nonneg_right ht hn
    grind
  · have h := OrderedRing.mul_le_mul_of_nonpos_left h2 (show s ≤ 0 by grind)
    have h' := OrderedRing.mul_le_mul_of_nonneg_right hs hn
    grind

theorem pair_bound {p : Pair R} {E gap cap low : R} (h : Fit p E gap cap low)
    (he : 0 ≤ E) (hg : 0 ≤ gap) (hc : 0 ≤ cap) (hl : 0 ≤ 9000000*low + gap) :
    9000000*24*(2*(p.slope*p.slope)-72000*E) ≤ cap*(36000000*E+2*gap) +
      9000000*4500000*(p.left.lap+p.right.lap) := by
  have h1 := h.minL
  have h2 := h.minR
  have a := cell_bound h.lhs hg (by grind)
  have b := cell_bound h.rhs hg (by grind)
  have c := slope_bound he h.slopeL h.slopeR h.endpointL h.endpointR
  have d := OrderedRing.mul_le_mul_of_nonneg_left h.center hc
  grind

def total (f : Pair R → R) : List (Pair R) → R
  | [] => 0
  | p :: ps => f p + total f ps

def mass (p : Pair R) := p.slope*p.slope
def flux (p : Pair R) := p.left.lap+p.right.lap
def one (_ : Pair R) : R := 1

theorem aggregate {E gap cap low : R} (he : 0 ≤ E) (hg : 0 ≤ gap)
    (hc : 0 ≤ cap) (hl : 0 ≤ 9000000*low + gap)
    (ps : List (Pair R)) (hf : ∀ p ∈ ps, Fit p E gap cap low) :
    9000000*24*(2*total mass ps-72000*E*total one ps) ≤
      cap*(36000000*E+2*gap)*total one ps + 9000000*4500000*total flux ps := by
  induction ps with
  | nil =>
    simp only [total]
    grind
  | cons p ps ih =>
    have h := pair_bound (hf p (by simp)) he hg hc hl
    have tail := ih (fun x hx => hf x (by simp [hx]))
    simp only [total, one, mass, flux] at *
    grind

/-- A pressure-midpoint certificate. The caller supplies the discrete
   minimum witness, telescoping on the ring and the exact sine moment. -/
structure System (ps : List (Pair R)) (m : Cell R) (E gap cap : R) : Prop where
  minimum : Row m cap gap
  lapmin : m.lap ≤ 0
  pairs : ∀ p ∈ ps, Fit p E gap cap m.h
  count : total one ps = 12
  moment : total mass ps = 1944000000
  cancellation : total flux ps = 0

theorem necessary {E gap cap : R} {ps : List (Pair R)} {m : Cell R}
    (S : System ps m E gap cap)
    (he : 0 ≤ E) (hg : 0 ≤ gap) (hc : 0 ≤ cap) :
    9000000*24*(3888000000-864000*E) ≤ cap*(36000000*E+2*gap)*12 := by
  have hm := minimum_principle S.minimum S.lapmin hg
  have ha := aggregate he hg hc hm ps S.pairs
  rw [S.count, S.moment, S.cancellation] at ha
  grind

/-- A pressure law affine in the load would have gap 0. Normalized site-pair
   errors at most 0.00059 would then yield this impossible system. -/
theorem no_affine (ps : List (Pair R)) (m : Cell R) :
    ¬ System ps m 59 0 32211328 := by
  intro S
  have ha := necessary S (by grind) (by grind) (by grind)
  grind

/-- With 0.00015 error tolerance, at least one pressure midpoint difference
   must be positive. The RHS is scaled by 10^12 as are the pressures. -/
theorem positive_curvature {ps : List (Pair R)} {m : Cell R} {gap : R}
    (S : System ps m 15 gap 32202880) (hg : 0 ≤ gap) :
    1022679 * 1000000000000 ≤ 1257925000 * gap := by
  have ha := necessary S (by grind) hg (by grind)
  grind

omit [LE R] [LT R] [LawfulOrderLT R] [IsLinearOrder R] [OrderedRing R] in
/-- Centered sampling cancels every odd power including the cubic. -/
theorem quadratic_slice (a b c d : R) :
    (a+b+c+d) + (a-b+c-d) - 2*a = 2*c := by grind

theorem pressure_mix {a b c gap dp : R} (ha : a ≤ gap) (hb : b ≤ gap)
    (hc : c ≤ gap) (mix : 5*dp = 3*a+b+c) : dp ≤ gap := by grind

/-- Inputs before the secant reduction. z+d, z-d and w are velocities
  at loads +1,-1 and 0. U,V,W are their cyclic Laplacians. -/
structure State (R : Type) where
  a : R
  b : R
  w : R
  z : R
  d : R
  U : R
  V : R
  W : R
  lap : R
  dp : R

def cell (u : State R) : Cell R :=
  ⟨u.w-u.z, u.d, u.lap, u.dp, u.a+u.b*(u.w+u.z), u.b⟩

structure Balance (u : State R) (gap : R) : Prop where
  amin : 9000000 ≤ u.a
  amax : u.a ≤ 13000000
  bmin : 24 ≤ u.b
  bmax : u.b ≤ 48
  low : 0 ≤ u.w
  minus : 0 ≤ u.z-u.d
  plus : 0 ≤ u.z+u.d
  lap : 2*u.lap = 2*u.W-u.U-u.V
  gap_bound : u.dp ≤ gap
  pressure : 2*u.dp = (u.a*(u.z+u.d)+u.b*(u.z+u.d)^2+4500000*u.U) +
      (u.a*(u.z-u.d)+u.b*(u.z-u.d)^2+4500000*u.V) -
      2*(u.a*u.w+u.b*u.w^2+4500000*u.W)

def ceiling (E : R) : R := 13000000+48*(400000+4*E)

theorem reduce_row {u : State R} {gap E : R} (b : Balance u gap)
    (hw : u.w ≤ 200000+2*E) (hz : u.z ≤ 200000+2*E) :
    Row (cell u) (ceiling E) gap := by
  have hm := b.minus
  have hp := b.plus
  have h := row_bounds b.amin b.amax b.bmin b.bmax b.low (by grind) hw hz
  exact ⟨h.1,h.2,b.bmin,b.gap_bound,secant b.lap b.pressure⟩

def pair (u v : State R) (s : R) : Pair R := ⟨cell u,cell v,s⟩

/-- Three measured pair errors in scaled units, with doubled means. -/
def pairMargin (x target E : R) := 2*target-2*E ≤ x ∧ x ≤ 2*target+2*E

theorem reduce_pair {u v : State R} {gap E lo s : R}
    (bu : Balance u gap) (bv : Balance v gap)
    (l : lo ≤ u.w-u.z) (r : lo ≤ v.w-v.z)
    (sl : -18000 ≤ s) (su : s ≤ 18000)
    (m : pairMargin (u.w+v.w) 100000 E)
    (p : pairMargin (u.z+u.d+(v.z+v.d)) (100000+s) E)
    (n : pairMargin (u.z-u.d+(v.z-v.d)) (100000-s) E) :
    Fit (pair u v s) E gap (ceiling E) lo := by
  have huw := bu.low
  have hvw := bv.low
  have hum := bu.minus
  have hup := bu.plus
  have hvm := bv.minus
  have hvp := bv.plus
  unfold pairMargin at m p n
  refine ⟨reduce_row bu (by grind) (by grind), reduce_row bv (by grind) (by grind),
    l,r,?_,?_,?_,sl,su⟩ <;> simp only [pair, cell] <;> grind

/-- All local hypotheses before reduction. The external modeling assumptions
    are a finite minimum witness, flux cancellation, a moment and positivity. -/
structure Slice (ps : List (Pair R)) (m : Cell R) (E gap : R) : Prop where
  samples : ∀ p ∈ ps, ∃ (u v : State R) (s : R), p = pair u v s ∧
    Balance u gap ∧ Balance v gap ∧
    m.h ≤ u.w-u.z ∧ m.h ≤ v.w-v.z ∧ -18000 ≤ s ∧ s ≤ 18000 ∧
    pairMargin (u.w+v.w) 100000 E ∧
    pairMargin (u.z+u.d+(v.z+v.d)) (100000+s) E ∧
    pairMargin (u.z-u.d+(v.z-v.d)) (100000-s) E
  witness : ∃ p ∈ ps, m = p.left ∨ m = p.right
  lapmin : m.lap ≤ 0
  count : total one ps = 12
  moment : total mass ps = 1944000000
  cancellation : total flux ps = 0

theorem from_slice {ps : List (Pair R)} {m : Cell R} {E gap : R}
    (S : Slice ps m E gap) : System ps m E gap (ceiling E) := by
  have h : ∀ p ∈ ps, Fit p E gap (ceiling E) m.h := by
    intro p hp
    obtain ⟨u,v,s,rfl,b,c,l,r,t,w,k,x,y⟩ := S.samples p hp
    exact reduce_pair b c l r t w k x y
  refine ⟨?_, S.lapmin, h, S.count, S.moment, S.cancellation⟩
  obtain ⟨p,hp,hl|hr⟩ := S.witness
  · rw [hl]; exact (h p hp).lhs
  · rw [hr]; exact (h p hp).rhs

theorem exclude_affine (ps : List (Pair R)) (m : Cell R) :
    ¬Slice ps m 59 0 := by
  intro S
  have h := from_slice S
  rw [show ceiling (59 : R) = 32211328 by unfold ceiling; grind] at h
  exact no_affine ps m h

theorem require_curvature {ps : List (Pair R)} {m : Cell R} {gap : R}
    (S : Slice ps m 15 gap) (hg : 0 ≤ gap) :
    1022679 * 1000000000000 ≤ 1257925000 * gap := by
  have h := from_slice S
  rw [show ceiling (15 : R) = 32202880 by unfold ceiling; grind] at h
  exact positive_curvature h hg
end Porous
#print axioms Porous.positive_min
#print axioms Porous.exclude_affine
#print axioms Porous.require_curvature
#print axioms Porous.quadratic_slice
#print axioms Porous.pressure_mix
