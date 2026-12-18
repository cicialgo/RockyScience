-- MX05
set_option autoImplicit false
set_option linter.unusedVariables false
set_option maxHeartbeats 500000
inductive Pairing (d : Nat) : List Nat → List Nat → Nat → Prop where
| nil (xs ys : List Nat) : Pairing d xs ys 0
| skipL {xs ys : List Nat} {k : Nat} (x : Nat) (h : Pairing d xs ys k) : Pairing d (x::xs) ys k
| skipR {xs ys : List Nat} {k : Nat} (y : Nat) (h : Pairing d xs ys k) : Pairing d xs (y::ys) k
| link {xs ys : List Nat} {k : Nat} (x y : Nat) (a : x ≤ y+d) (b : y ≤ x+d) (h : Pairing d xs ys k) : Pairing d (x::xs) (y::ys) (k+1)
def countHits (d : Nat) : Nat → List Nat → List Nat → Nat
| 0, _, _ => 0
| _+1, [], _ => 0
| _+1, _::_, [] => 0
| n+1, x::xs, y::ys =>
    if x+d < y then countHits d n xs (y::ys)
    else if y+d < x then countHits d n (x::xs) ys
    else countHits d n xs ys + 1
theorem aux (d : Nat) (xs ys : List Nat) (k : Nat) (h : Pairing d xs ys k) :
    k ≤ xs.length ∧ k ≤ ys.length := by
  <<LEMMA>>
#print axioms aux
theorem claim (d n : Nat) (xs ys : List Nat)
    (hx : xs.Pairwise (fun a b => a ≤ b))
    (hy : ys.Pairwise (fun a b => a ≤ b))
    (hs : xs.length + ys.length ≤ n) :
    Pairing d xs ys (countHits d n xs ys) ∧
    ∀ k, Pairing d xs ys k → k ≤ countHits d n xs ys := by
  <<CLAIM>>
#print axioms claim
