-- MX04
set_option autoImplicit false
set_option linter.unusedVariables false
set_option maxHeartbeats 500000
def edge : Int → List Int → Int
  | p, [] => p
  | _, x::xs => edge x xs
def mass : List Int → Int
  | [] => 0
  | x::xs => x + mass xs
def energy : List Int → Int
  | [] => 0
  | x::xs => x*x + energy xs
def sweep : Int → List Int → List Int
  | _, [] => []
  | p, x::xs => (p+x)::sweep x xs
def pulse (xs : List Int) := sweep (edge 0 xs) xs
def advance : Nat → List Int → List Int
  | 0, xs => xs
  | n+1, xs => advance n (pulse xs)
theorem aux (p : Int) (xs : List Int) :
    mass (sweep p xs) + edge p xs = p + 2 * mass xs := by
  <<LEMMA>>
#print axioms aux
theorem claim (n : Nat) (xs : List Int) :
    mass (advance (n+1) xs) = 2^(n+1) * mass xs ∧
    energy (advance (n+1) xs) ≤ 4^(n+1) * energy xs ∧
    (energy (advance (n+1) xs) = 4^(n+1) * energy xs ↔ ∃ c : Int, ∀ x ∈ xs, x = c) := by
  <<CLAIM>>
#print axioms claim
