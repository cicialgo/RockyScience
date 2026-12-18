import Init

/- A finite experiment with bounded uncertainty. No probability law is assumed. -/
namespace Robust

variable {Q Y H : Type} {n : Nat}
abbrev Trace (Q Y : Type) := List (Q × Y)

inductive Plan (Q Y : Type) : Nat → Type where
  | stop : Plan Q Y 0
  | ask {n : Nat} (q : Q) (next : Y → Plan Q Y n) : Plan Q Y (n+1)

def Follows : {n : Nat} → Plan Q Y n → Trace Q Y → Prop
  | _, .stop => fun t => t = []
  | _, .ask q k => fun t => ∃ y u, t = (q,y)::u ∧ Follows (k y) u

def Near (x y r : Nat) : Prop := x ≤ y + r ∧ y ≤ x + r

/-- An uncertainty model may depend jointly on the complete transcript. -/
def Certified (fits : H → Trace Q Y → Prop) (target : H → Nat)
    (p : Plan Q Y n) (d : Trace Q Y → Nat) (r : Nat) : Prop :=
  ∀ t, Follows p t → ∀ x, fits x t → Near (target x) (d t) r

def Narrow (fits : H → Trace Q Y → Prop) (target : H → Nat)
    (p : Plan Q Y n) (r : Nat) : Prop :=
  ∀ t, Follows p t → ∀ x, fits x t → ∀ y, fits y t →
    target x ≤ target y + (r + r)

variable {fits : H → Trace Q Y → Prop} {target : H → Nat} {p : Plan Q Y n}
  {d : Trace Q Y → Nat} {r : Nat}

theorem necessary (h : Certified fits target p d r) : Narrow fits target p r := by
  intro t legal x hx y hy
  rw [← Nat.add_assoc]
  exact Nat.le_trans (h t legal x hx).1 (Nat.add_le_add_right (h t legal y hy).2 r)

-- Elementary arithmetic with no extensionality dependencies.
def lower : Nat → Nat → Nat
  | m, 0 => m
  | 0, _+1 => 0
  | m+1, k+1 => lower m k

theorem lower_iff (m k b : Nat) : lower m k ≤ b ↔ m ≤ b + k := by
  induction k generalizing m with
  | zero => rw [lower, Nat.add_zero]
  | succ k ih =>
    cases m with
    | zero => exact ⟨fun _ => Nat.zero_le _, fun _ => Nat.zero_le _⟩
    | succ m =>
      exact ⟨fun h => Nat.succ_le_succ ((ih m).mp h),
             fun h => (ih m).mpr (Nat.le_of_succ_le_succ h)⟩

/-- Compute the largest lower endpoint, with the value zero on an empty set. -/
def endpoint (f : H → Nat) : List H → Nat
  | [] => 0
  | x :: xs =>
    let v := endpoint f xs
    if f x ≤ v then v else f x

theorem endpoint_iff (f : H → Nat) (xs : List H) (b : Nat) :
    endpoint f xs ≤ b ↔ ∀ x, x ∈ xs → f x ≤ b := by
  induction xs with
  | nil => exact ⟨(fun _ x h => nomatch h), fun _ => Nat.zero_le _⟩
  | cons x xs ih =>
    have left : f x ≤ endpoint f (x :: xs) := by
      rw [endpoint.eq_2 f x xs]
      by_cases h : f x ≤ endpoint f xs
      · rw [if_pos h]; exact h
      · rw [if_neg h]; exact Nat.le_refl _
    have right : endpoint f xs ≤ endpoint f (x :: xs) := by
      rw [endpoint.eq_2 f x xs]
      by_cases h : f x ≤ endpoint f xs
      · rw [if_pos h]; exact Nat.le_refl _
      · rw [if_neg h]; exact Nat.le_of_not_le h
    constructor
    · intro h y mem
      cases mem with
      | head => exact Nat.le_trans left h
      | tail _ m => exact ih.mp (Nat.le_trans right h) y m
    · intro h
      rw [endpoint.eq_2 f x xs]
      by_cases u : f x ≤ endpoint f xs
      · rw [if_pos u]; exact ih.mpr (fun y m => h y (.tail x m))
      · rw [if_neg u]; exact h x (.head xs)

def decoder (worlds : Trace Q Y → List H) (f : H → Nat) (radius : Nat)
    (t : Trace Q Y) := endpoint (fun x => lower (f x) radius) (worlds t)

/-- Construct a decoder whenever every shared transcript has diameter at most 2r. -/
theorem sufficient (worlds : Trace Q Y → List H)
    (complete : ∀ t x, x ∈ worlds t ↔ fits x t)
    (h : Narrow fits target p r) :
    Certified fits target p (decoder worlds target r) r := by
  intro t legal x hx
  let f := fun y => lower (target y) r
  constructor
  · apply (lower_iff _ _ _).mp
    exact (endpoint_iff f (worlds t) _).mp (Nat.le_refl _) x ((complete t x).mpr hx)
  · apply (endpoint_iff f (worlds t) _).mpr
    intro y hy
    apply (lower_iff _ _ _).mpr
    rw [Nat.add_assoc]
    exact h t legal y ((complete t y).mp hy) x hx

theorem sharp (worlds : Trace Q Y → List H)
    (complete : ∀ t x, x ∈ worlds t ↔ fits x t) :
    (∃ d, Certified fits target p d r) ↔ Narrow fits target p r :=
  ⟨fun ⟨_,h⟩ => necessary h, fun h => ⟨_, sufficient worlds complete h⟩⟩

def feed (a : Q → Y) (xs : List Q) : Trace Q Y := xs.map (fun q => (q,a q))

/-- Trace the actual adaptive policy under a prescribed reply table. -/
def purchases (a : Q → Y) : {n : Nat} → Plan Q Y n → List Q
  | _, .stop => []
  | _, .ask q k => q :: purchases a (k (a q))

theorem forced (p : Plan Q Y n) (a : Q → Y) :
    (purchases a p).length = n ∧ Follows p (feed a (purchases a p)) := by
  induction p with
  | stop => exact ⟨rfl, rfl⟩
  | ask q k ih =>
    exact ⟨congrArg Nat.succ (ih (a q)).1, a q, _, rfl, (ih (a q)).2⟩

/-- Different lists of purchases may leave different pairs unresolved.
    The witness table need not itself be an admissible world. -/
theorem obstruction (a : Q → Y)
    (block : ∀ xs : List Q, xs.length = n →
        ∃ x y, fits x (feed a xs) ∧ fits y (feed a xs) ∧
          target y + (r + r) < target x) (p : Plan Q Y n) (d : Trace Q Y → Nat) :
    ¬ Certified fits target p d r := by
  intro h
  have u := forced p a
  obtain ⟨x,y,hx,hy,bad⟩ := block (purchases a p) u.1
  exact Nat.not_lt_of_ge (necessary h _ u.2 x hx y hy) bad

/-- A per-reading relation permits any sequence of separately allowed errors. -/
def Fits (ok : H → Q → Y → Prop) (x : H) : Trace Q Y → Prop
  | [] => True
  | (q,y) :: t => ok x q y ∧ Fits ok x t

theorem shared {ok : H → Q → Y → Prop} {x y : H}
    (overlap : ∀ q, ∃ z, ok x q z ∧ ok y q z) (p : Plan Q Y n) :
    ∃ t, Follows p t ∧ Fits ok x t ∧ Fits ok y t := by
  induction p with
  | stop => exact ⟨[],rfl,trivial,trivial⟩
  | ask q k ih =>
    obtain ⟨z,hx,hy⟩ := overlap q
    obtain ⟨t,l,u,v⟩ := ih z
    exact ⟨(q,z)::t, ⟨z,t,rfl,l⟩, ⟨hx,u⟩, ⟨hy,v⟩⟩

theorem unavoidable {ok : H → Q → Y → Prop} {x y : H}
    (overlap : ∀ q, ∃ z, ok x q z ∧ ok y q z)
    (h : Certified (Fits ok) target p d r) :
    target x ≤ target y + (r + r) := by
  obtain ⟨t,l,u,v⟩ := shared overlap p
  exact necessary h t l x u y v

theorem relax {s : Nat} (h : Certified fits target p d r)
    (le : r ≤ s) : Certified fits target p d s := by
  intro t legal x hx
  obtain ⟨u,v⟩ := h t legal x hx
  exact ⟨Nat.le_trans u (Nat.add_le_add_left le _), Nat.le_trans v (Nat.add_le_add_left le _)⟩

namespace Circuit

abbrev Level := Fin 6
abbrev Code := Fin 13
abbrev Device := Level × Level
abbrev Probe := Bool × Bool

def ohms (x : Level) := x.val + 3
def total (x : Device) := ohms x.1 + ohms x.2
def site (x : Device) (right : Bool) := if right then x.2 else x.1
def voltage (strong : Bool) (x : Level) := (if strong then 6 else 1) * ohms x

-- A four-tick ADC bin intersects the set of raw readings with error at most one.
abbrev bin (v : Nat) (y : Code) := 4*y.val ≤ v+1 ∧ v ≤ 4*y.val+4
abbrev weak (x : Device) (right : Bool) (y : Code) :=
  bin (voltage false (site x right)) y
abbrev rich (x : Device) (q : Probe) (y : Code) :=
  bin (voltage q.2 (site x q.1)) y

abbrev allowed (v : Nat) (y : Code) (z : Fin 50) :=
  z.val ≤ v + 1 ∧ v ≤ z.val + 1 ∧ z.val / 4 = y.val

def proposed (v : Nat) (y : Code) : Fin 50 :=
  ⟨(if v + 1 ≤ 4*y.val+3 then v+1 else 4*y.val+3) % 50, Nat.mod_lt _ (by decide)⟩

set_option maxRecDepth 8192 in
set_option maxHeartbeats 4000000 in
theorem exact_adc : ∀ g : Bool, ∀ x : Level, ∀ y : Code,
    bin (voltage g x) y ↔ ∃ z, allowed (voltage g x) y z := by
  have witness : ∀ g : Bool, ∀ x : Level, ∀ y : Code, bin (voltage g x) y →
      allowed (voltage g x) y (proposed (voltage g x) y) := by decide +kernel
  have converse : ∀ g : Bool, ∀ x : Level, ∀ y : Code, ∀ z : Fin 50,
      allowed (voltage g x) y z → bin (voltage g x) y := by decide +kernel
  intro g x y
  exact ⟨(fun h => ⟨_,witness g x y h⟩), (fun ⟨z,h⟩ => converse g x y z h)⟩

def unbin (y : Code) := (4*y.val + 5) / 6

theorem high_exact : ∀ x : Level, ∀ y : Code,
    bin (voltage true x) y → unbin y = ohms x := by
  decide +kernel

def low : Level := ⟨0,by decide⟩
def high : Level := ⟨5,by decide⟩
def weakCode : Code := ⟨1,by decide⟩
def highCode : Code := ⟨4,by decide⟩

theorem weak_lower (p : Plan Bool Code n) (d : Trace Bool Code → Nat) :
    ¬ Certified (Fits weak) total p d 4 := by
  intro h
  have same : ∀ q, ∃ z, weak (high,high) q z ∧ weak (low,low) q z := by
    intro q
    refine ⟨weakCode, ?_⟩
    cases q <;> decide
  exact (by decide : ¬16 ≤ 6+(4+4)) (unavoidable same h)

theorem weak_upper (p : Plan Bool Code n) :
    Certified (Fits weak) total p (fun _ => 11) 5 := by
  intro _ _ x _
  have bound : ∀ a b : Level, ohms a + ohms b ≤ 11+5 ∧ 11 ≤ ohms a + ohms b + 5 := by
    decide +kernel
  exact bound x.1 x.2

def neutral (q : Probe) : Code := if q.2 then highCode else weakCode

theorem single_lower (p : Plan Probe Code 1) (d : Trace Probe Code → Nat) :
    ¬ Certified (Fits rich) total p d 2 := by
  apply obstruction neutral
  intro xs len
  cases xs with
  | nil => exact False.elim (Nat.noConfusion len)
  | cons q rest =>
    cases rest with
    | cons => exact False.elim (Nat.noConfusion (Nat.succ.inj len))
    | nil =>
      obtain ⟨side,boost⟩ := q
      cases side with
      | false =>
        refine ⟨(low,high),(low,low),⟨?_,trivial⟩,⟨?_,trivial⟩,?_⟩
        all_goals cases boost <;> decide
      | true =>
        refine ⟨(high,low),(low,low),⟨?_,trivial⟩,⟨?_,trivial⟩,?_⟩
        all_goals cases boost <;> decide

def one : Plan Probe Code 1 := .ask (false,true) (fun _ => .stop)
def estimateOne : Trace Probe Code → Nat
  | [] => 0
  | u::_ => unbin u.2 + 5

theorem single_upper : Certified (Fits rich) total one estimateOne 3 := by
  intro t path x h
  obtain ⟨y,u,e,_⟩ := path
  subst t
  have eq : unbin y = ohms x.1 := high_exact x.1 y h.1
  change Near (ohms x.1 + ohms x.2) (unbin y + 5) 3
  rw [eq]
  have bound : ∀ a b : Level,
      ohms a + ohms b ≤ (ohms a + 5) + 3 ∧ ohms a + 5 ≤ (ohms a + ohms b) + 3 := by
    decide +kernel
  exact bound x.1 x.2

def two : Plan Probe Code 2 :=
  .ask (false,true) (fun _ => .ask (true,true) (fun _ => .stop))

def estimateTwo : Trace Probe Code → Nat
  | [] => 0
  | [_] => 0
  | u::v::_ => unbin u.2 + unbin v.2

theorem exact_two : Certified (Fits rich) total two estimateTwo 0 := by
  intro t path x h
  obtain ⟨a,u,e,b,v,f,_⟩ := path
  subst t
  subst u
  have ex : unbin a = ohms x.1 := high_exact x.1 a h.1
  have ey : unbin b = ohms x.2 := high_exact x.2 b h.2.1
  change Near (ohms x.1 + ohms x.2) (unbin a + unbin b) 0
  rw [ex, ey]
  exact ⟨Nat.le_refl _,Nat.le_refl _⟩

/-- Any fixed pair with different totals has a separating probe. -/
theorem pair_separable (x y : Device) (different : total x ≠ total y) :
    ∃ q, ∀ z, rich x q z → rich y q z → False := by
  by_cases left : ohms x.1 = ohms y.1
  · refine ⟨(true,true),?_⟩
    intro z a b
    have right := (high_exact x.2 z a).symm.trans (high_exact y.2 z b)
    apply different
    unfold total
    rw [left, right]
  · refine ⟨(false,true),?_⟩
    intro z a b
    exact left ((high_exact x.1 z a).symm.trans (high_exact y.1 z b))

def Achievable (ok : Device → Q → Code → Prop) (budget radius : Nat) : Prop :=
  ∃ p : Plan Q Code budget, ∃ d, Certified (Fits ok) total p d radius

def repeatLeft : (k : Nat) → Plan Bool Code k
  | 0 => .stop
  | k+1 => .ask false (fun _ => repeatLeft k)

theorem weak_threshold (budget radius : Nat) :
    Achievable weak budget radius ↔ 5 ≤ radius := by
  constructor
  · rintro ⟨p,d,h⟩
    exact Nat.le_of_not_lt (fun u =>
      weak_lower p d (relax h (Nat.le_of_lt_succ u)))
  · intro ge
    exact ⟨repeatLeft budget,_,relax (weak_upper _) ge⟩

theorem single_threshold (radius : Nat) :
    Achievable rich 1 radius ↔ 3 ≤ radius := by
  constructor
  · rintro ⟨p,d,h⟩
    exact Nat.le_of_not_lt (fun u =>
      single_lower p d (relax h (Nat.le_of_lt_succ u)))
  · intro ge
    exact ⟨one,estimateOne,relax single_upper ge⟩

theorem two_threshold : Achievable rich 2 0 := ⟨two,estimateTwo,exact_two⟩

end Circuit
end Robust

#print axioms Robust.necessary
#print axioms Robust.lower_iff
#print axioms Robust.endpoint_iff
#print axioms Robust.sufficient
#print axioms Robust.sharp
#print axioms Robust.forced
#print axioms Robust.obstruction
#print axioms Robust.shared
#print axioms Robust.unavoidable
#print axioms Robust.relax
#print axioms Robust.Circuit.exact_adc
#print axioms Robust.Circuit.high_exact
#print axioms Robust.Circuit.weak_lower
#print axioms Robust.Circuit.weak_upper
#print axioms Robust.Circuit.single_lower
#print axioms Robust.Circuit.single_upper
#print axioms Robust.Circuit.exact_two

#print axioms Robust.Circuit.pair_separable
#print axioms Robust.Circuit.weak_threshold
#print axioms Robust.Circuit.single_threshold
#print axioms Robust.Circuit.two_threshold
