import Init

/- Distance criteria for a decision made after one batch of readings.
   Each channel is read at most once. The alphabet may have any size. -/
namespace Channel

variable {Q A H : Type} [DecidableEq A]

/-- Count the coordinates of a panel on which two tables disagree. -/
def distance (x y : Q → A) : List Q → Nat
  | [] => 0
  | q :: qs => distance x y qs + (if x q = y q then 0 else 1)

theorem local_triangle (x y z : A) :
    (if x = y then 0 else 1) ≤
      (if x = z then 0 else 1) + (if y = z then 0 else 1) := by
  by_cases h : x = y
  · rw [if_pos h]
    exact Nat.zero_le _
  · rw [if_neg h]
    by_cases e : x = z
    · have n : y ≠ z := fun p => h (e.trans p.symm)
      rw [if_neg n]
      exact Nat.le_add_left _ _
    · rw [if_neg e]
      exact Nat.le_add_right _ _

theorem triangle (x y z : Q → A) (qs : List Q) :
    distance x y qs ≤ distance x z qs + distance y z qs := by
  induction qs with
  | nil => exact Nat.le_refl _
  | cons q qs ih =>
    rw [distance, distance, distance, Nat.add_add_add_comm]
    exact Nat.add_le_add ih (local_triangle (x q) (y q) (z q))

theorem same_readings (x y z : Q → A) (qs : List Q)
    (h : ∀ q, q ∈ qs → y q = z q) :
    distance x y qs = distance x z qs := by
  induction qs with
  | nil => rfl
  | cons q qs ih =>
    rw [distance, distance, h q (.head qs), ih (fun r m => h r (.tail q m))]

variable [DecidableEq Q]

/-- Add a reading on a fresh channel without disturbing the tail. -/
theorem overwrite (x z : Q → A) (q : Q) (a : A) (qs : List Q)
    (fresh : ∀ u, u ∈ qs → q ≠ u) :
    distance x (fun u => if q = u then a else z u) (q :: qs) =
    distance x z qs + (if x q = a then 0 else 1) := by
  rw [distance, if_pos (Eq.refl q)]
  exact congrArg (fun n => n + (if x q = a then 0 else 1))
    (same_readings _ _ _ qs (fun u m => if_neg (fresh u m)))

/-- If the budget sum covers all disagreements, build a common reply.
    Each mismatch is assigned to one of the two changes allowed there. -/
theorem build_common (x y : Q → A) (qs : List Q) (nd : qs.Nodup)
    (a b : Nat) (limit : distance x y qs ≤ a + b) :
    ∃ z, distance x z qs ≤ a ∧ distance y z qs ≤ b := by
  induction qs generalizing a b with
  | nil => exact ⟨x, Nat.zero_le _, Nat.zero_le _⟩
  | cons q qs ih =>
    have fresh := (List.pairwise_cons.mp nd).1
    have tail := (List.pairwise_cons.mp nd).2
    rw [distance] at limit
    by_cases eq : x q = y q
    · rw [if_pos eq] at limit
      obtain ⟨z,hx,hy⟩ := ih tail a b limit
      refine ⟨fun u => if q = u then y q else z u, ?_, ?_⟩
      · rw [overwrite _ _ _ _ _ fresh, if_pos eq]
        exact hx
      · rw [overwrite _ _ _ _ _ fresh, if_pos (Eq.refl _)]
        exact hy
    · rw [if_neg eq] at limit
      cases b with
      | succ b =>
        obtain ⟨z,hx,hy⟩ := ih tail a b (Nat.le_of_succ_le_succ limit)
        refine ⟨fun u => if q = u then x q else z u, ?_, ?_⟩
        · rw [overwrite _ _ _ _ _ fresh, if_pos (Eq.refl _)]
          exact hx
        · rw [overwrite _ _ _ _ _ fresh, if_neg (Ne.symm eq)]
          exact Nat.succ_le_succ hy
      | zero =>
        cases a with
        | zero => exact False.elim (Nat.not_succ_le_zero _ limit)
        | succ a =>
          obtain ⟨z,hx,hy⟩ := ih tail a 0 (Nat.le_of_succ_le_succ limit)
          refine ⟨fun u => if q = u then y q else z u, ?_, ?_⟩
          · rw [overwrite _ _ _ _ _ fresh, if_neg eq]
            exact Nat.succ_le_succ hx
          · rw [overwrite _ _ _ _ _ fresh, if_pos (Eq.refl _)]
            exact hy

theorem overlap (x y : Q → A) (qs : List Q) (nd : qs.Nodup) (a b : Nat) :
    (∃ z, distance x z qs ≤ a ∧ distance y z qs ≤ b) ↔ distance x y qs ≤ a + b :=
  ⟨fun ⟨z,hx,hy⟩ => Nat.le_trans (triangle x y z qs) (Nat.add_le_add hx hy),
   build_common x y qs nd a b⟩

theorem remaining (e s n : Nat) (spent : s ≤ n) : e + s ≤ n ↔ e ≤ n - s := by
  induction s generalizing n with
  | zero => rw [Nat.sub_zero, Nat.add_zero]
  | succ s ih =>
    cases n with
    | zero => exact False.elim (Nat.not_succ_le_zero _ spent)
    | succ n =>
      rw [Nat.succ_sub_succ]
      have a := ih n (Nat.le_of_succ_le_succ spent)
      exact ⟨fun h => a.mp (Nat.le_of_succ_le_succ h),
             fun h => Nat.succ_le_succ (a.mpr h)⟩

omit [DecidableEq Q] in
theorem tail_fresh (p s : List Q) (legal : (p ++ s).Nodup) : s.Nodup := by
  induction p with
  | nil => exact legal
  | cons q p ih => exact ih (List.pairwise_cons.mp legal).2

/-- The experimenter sees only the acquired coordinates. -/
abbrev Record (Q A : Type) := List (Q × A)

def capture (p : List Q) (u : Q → A) : Record Q A := p.map (fun q => (q, u q))

def errors (f : Q → A) : Record Q A → Nat
  | [] => 0
  | (q,a) :: t => errors f t + (if f q = a then 0 else 1)

omit [DecidableEq Q] in
theorem captured (x u : Q → A) (p : List Q) :
    errors x (capture p u) = distance x u p := by
  induction p with
  | nil => rfl
  | cons q p ih =>
    change errors x ((q,u q) :: capture p u) = _
    rw [errors, distance, ih]

def select (cost : H → Nat) (b : Nat) : List H → Option H
  | [] => none
  | x :: xs => if cost x ≤ b then some x else select cost b xs

theorem select_unique (cost : H → Nat) (b : Nat) (xs : List H) (x : H)
    (member : x ∈ xs) (ok : cost x ≤ b)
    (unique : ∀ y, y ∈ xs → cost y ≤ b → y = x) :
    select cost b xs = some x := by
  induction xs with
  | nil => cases member
  | cons y ys ih =>
    rw [select]
    by_cases good : cost y ≤ b
    · rw [if_pos good]
      exact congrArg some (unique y (.head ys) good)
    · rw [if_neg good]
      have mem : x ∈ ys := by
        cases member with
        | head => exact False.elim (good ok)
        | tail _ m => exact m
      exact ih mem (fun z m h => unique z (.tail y m) h)

/-- A single deterministic decoder applies after every history. -/
def decode (F : H → Q → A) (xs : List H) (b : Nat)
    (first last : Record Q A) : Option H :=
  select (fun x => errors (F x) last + errors (F x) first) b xs

/-- Two survivors must have more differences than their residual budgets combined. -/
def Apart (F : H → Q → A) (xs : List H) (b : Nat)
    (p : List Q) (u : Q → A) (s : List Q) : Prop :=
  ∀ x, x ∈ xs → distance (F x) u p ≤ b →
  ∀ y, y ∈ xs → distance (F y) u p ≤ b → x ≠ y →
    (b - distance (F x) u p) + (b - distance (F y) u p) < distance (F x) (F y) s

/-- After a given first reply, every admissible continuation must decode correctly. -/
def Correct (F : H → Q → A) (xs : List H) (b : Nat)
    (p : List Q) (u : Q → A) (s : List Q)
    (d : Record Q A → Record Q A → Option H) : Prop :=
  ∀ v x, x ∈ xs → distance (F x) v s + distance (F x) u p ≤ b →
    d (capture p u) (capture s v) = some x

variable {F : H → Q → A} {xs : List H} {b : Nat} {p s : List Q} {u : Q → A}

theorem necessary {d : Record Q A → Record Q A → Option H}
    (legal : (p ++ s).Nodup) (works : Correct F xs b p u s d) :
    Apart F xs b p u s := by
  intro x ix hx y iy hy ne
  apply Nat.lt_of_not_ge
  intro bound
  obtain ⟨z,ax,ay⟩ := build_common (F x) (F y) s (tail_fresh p s legal) _ _ bound
  have same := (works z x ix ((remaining _ _ _ hx).mpr ax)).symm.trans
                (works z y iy ((remaining _ _ _ hy).mpr ay))
  exact ne (Option.some.inj same)

variable [DecidableEq H]

omit [DecidableEq Q] in
theorem sufficient (h : Apart F xs b p u s) :
    Correct F xs b p u s (decode F xs b) := by
  intro v x ix hx
  unfold decode
  apply select_unique _ _ _ x ix
  · rw [captured, captured]
    exact hx
  · intro y iy hy
    rw [captured, captured] at hy
    by_cases eq : y = x
    · exact eq
    · have px := Nat.le_trans (Nat.le_add_left _ _) hx
      have py := Nat.le_trans (Nat.le_add_left _ _) hy
      have gap := h y iy py x ix px eq
      have ax := (remaining _ _ _ px).mp hx
      have ay := (remaining _ _ _ py).mp hy
      have bad := Nat.le_trans (triangle (F y) (F x) v s) (Nat.add_le_add ay ax)
      exact False.elim (Nat.not_lt_of_ge bad gap)

/-- Exact condition after a particular first batch and received string. -/
theorem block_iff (legal : (p ++ s).Nodup) :
    (∃ d, Correct F xs b p u s d) ↔ Apart F xs b p u s :=
  ⟨fun ⟨_,works⟩ => necessary legal works, fun h => ⟨_,sufficient h⟩⟩

/-- The second block can depend only on the acquired first record.
    One decoder must work for every attainable first reply. -/
theorem policy_iff (choose : Record Q A → List Q)
    (legal : ∀ w : Q → A, (p ++ choose (capture p w)).Nodup) :
    (∃ d, ∀ w : Q → A, Correct F xs b p w (choose (capture p w)) d) ↔
      ∀ w : Q → A, Apart F xs b p w (choose (capture p w)) :=
  ⟨fun ⟨_,works⟩ w => necessary (legal w) (works w),
   fun h => ⟨decode F xs b,fun w => sufficient (h w)⟩⟩

/-- One arbitrary substitution, with the two initial disagreement counts visible. -/
theorem one_error (legal : (p ++ s).Nodup) :
    (∃ d, Correct F xs 1 p u s d) ↔
    ∀ x, x ∈ xs → distance (F x) u p ≤ 1 →
    ∀ y, y ∈ xs → distance (F y) u p ≤ 1 → x ≠ y →
      (1 - distance (F x) u p) + (1 - distance (F y) u p) <
        distance (F x) (F y) s :=
  block_iff legal

/-- No prefix. Each pair of distinct models must be at distance at least three. -/
theorem fixed_panel (F : H → Q → A) (xs : List H) (s : List Q) (legal : s.Nodup) :
    (∃ d : Record Q A → Option H, ∀ v x, x ∈ xs → distance (F x) v s ≤ 1 →
      d (capture s v) = some x) ↔
    ∀ x, x ∈ xs → ∀ y, y ∈ xs → x ≠ y → 3 ≤ distance (F x) (F y) s := by
  constructor
  · rintro ⟨d,hd⟩ x ix y iy ne
    have cert : Correct F xs 1 [] (F x) s (fun _ => d) := by
      intro v a ia ha
      exact hd v a ia ha
    exact necessary (p := []) legal cert x ix (Nat.zero_le _) y iy (Nat.zero_le _) ne
  · intro good
    refine ⟨decode F xs 1 [], ?_⟩
    intro v x ix hx
    have apart : Apart F xs 1 [] (F x) s :=
      fun a ia _ b ib _ ne => good a ia b ib ne
    exact sufficient apart v x ix hx

end Channel

#print axioms Channel.local_triangle
#print axioms Channel.triangle
#print axioms Channel.same_readings
#print axioms Channel.overwrite
#print axioms Channel.build_common
#print axioms Channel.overlap
#print axioms Channel.remaining
#print axioms Channel.tail_fresh
#print axioms Channel.captured
#print axioms Channel.select_unique
#print axioms Channel.necessary
#print axioms Channel.sufficient
#print axioms Channel.block_iff
#print axioms Channel.policy_iff
#print axioms Channel.one_error
#print axioms Channel.fixed_panel
