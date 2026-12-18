-- M173_Hard
set_option autoImplicit false
set_option linter.unusedVariables false
set_option maxHeartbeats 500000
def obs {A : Type} (x w : A → Int) (n : Nat) : List A → Int
| [] => 0
| i::s => w i * (x i)^n + obs x w n s
theorem aux {A : Type} [DecidableEq A] (L : List A) (x c : A → Int)
    (h : L.Nodup)
    (hid : ∀ f g : A → Int, (∀ n, n < L.length →
      obs x (fun i => c i * f i) n L = obs x (fun i => c i * g i) n L) →
      ∀ i ∈ L, f i = g i) :
    (∀ i ∈ L, c i ≠ 0) ∧ (∀ i ∈ L, ∀ j ∈ L, x i = x j → i = j) := by
  <<LEMMA>>
#print axioms aux
theorem claim {A : Type} [DecidableEq A] (L : List A) (x c : A → Int)
    (h : L.Nodup) :
    (∀ f g : A → Int, (∀ n, n < L.length →
      obs x (fun i => c i * f i) n L = obs x (fun i => c i * g i) n L) →
      ∀ i ∈ L, f i = g i) ↔
    (∀ i ∈ L, c i ≠ 0) ∧ (∀ i ∈ L, ∀ j ∈ L, x i = x j → i = j) := by
  <<CLAIM>>
#print axioms claim
