-- MX06
set_option autoImplicit false
set_option linter.unusedVariables false
set_option maxHeartbeats 500000
def area : Nat → List Nat → Nat
  | _, [] => 0
  | p, x::xs => p + x + area x xs
def lastSample : Nat → List Nat → Nat
  | p, [] => p
  | _, x::xs => lastSample x xs
def issued (d : Nat) : Nat → Nat → List Nat → Nat
  | _, _, [] => 0
  | p, r, x::xs => (r + p + x) / d + issued d x ((r + p + x) % d) xs
theorem aux (p : Nat) (xs ys : List Nat) :
    area p (xs ++ ys) = area p xs + area (lastSample p xs) ys := by
  <<LEMMA>>
#print axioms aux
theorem claim (d p q a b : Nat) (xs : List Nat) (hd : 0 < d) (hb : b < d) :
    (∀ ys, q + issued d a b ys = area p (xs ++ ys) / d) ↔
    q = area p xs / d ∧ a + b = lastSample p xs + area p xs % d := by
  <<CLAIM>>
#print axioms claim
