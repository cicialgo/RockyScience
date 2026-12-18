-- M174_Hard
set_option autoImplicit false
set_option linter.unusedVariables false
set_option maxHeartbeats 500000
open Classical in
noncomputable def tally {X : Type} (P : X → Prop) : List X → Nat
| [] => 0
| x::s => (if P x then 1 else 0) + tally P s
def enter {X A : Type} (T : X → Prop) (D : X → A → Prop)
    (R : X → A → X → Prop) : Nat → X → Prop
| 0, x => T x
| n+1, x => enter T D R n x ∨
    ∃ a, D x a ∧ ∀ y, R x a y → enter T D R n y
theorem aux {X A : Type} (T : X → Prop) (D : X → A → Prop) (R : X → A → X → Prop)
    (f : X → A) (r : X → Nat)
    (hr : ∀ x, ¬ T x → D x (f x) ∧ ∀ y, R x (f x) y → r y < r x)
    (U : X → Prop) (hne : ∃ x, U x) (hdisj : ∀ x, U x → ¬ T x) :
    ∃ x, U x ∧ ∃ a, D x a ∧ ∀ y, R x a y → ¬ U y := by
  <<LEMMA>>
#print axioms aux
theorem claim {X A : Type} (L : List X) (hc : ∀ x, x ∈ L)
    (T : X → Prop) (D : X → A → Prop) (R : X → A → X → Prop)
    (a0 : A) (he : ∀ x a, D x a → ∃ y, R x a y) :
    (∀ U : X → Prop, (∃ x, U x) → (∀ x, U x → ¬ T x) →
      ∃ x, U x ∧ ∃ a, D x a ∧ ∀ y, R x a y → ¬ U y) ↔
    (∃ f : X → A, ∃ r : X → Nat, ∀ x, r x ≤ L.length ∧
      (¬ T x → D x (f x) ∧ ∀ y, R x (f x) y → r y < r x)) := by
  <<CLAIM>>
#print axioms claim
