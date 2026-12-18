-- M168_Hard
set_option autoImplicit false
set_option linter.unusedVariables false
set_option maxHeartbeats 500000
def Orbit (a b : Int) (x : Nat → Int) : Prop :=
  ∀ i, x (i + 2) = a * x (i + 1) - b*b * x i
def tr (a b : Int) : Nat → Int
| 0 => 2
| 1 => a
| i+2 => a * tr a b (i+1) - b*b * tr a b i
def Fits (a b : Int) (s : Nat) (z : Nat → Int) : Prop :=
  z 2 ≠ z 1 ∧
  ∃ (x : Nat → Int) (u c : Int), u ≠ 0 ∧ Orbit a b x ∧
    x 0 = u * z 0 + c ∧
    x s = b^s * (u * z 1 + c) ∧
    x (s+s) = b^s * b^s * (u * z 2 + c) ∧
    x (s+s+s) = b^s * b^s * b^s * (u * z 3 + c)
def Survey (a b : Int) (m : Nat) (z w v : Nat → Int) : Prop :=
  Fits a b m z ∧ Fits a b (m+1) w ∧ Fits a b (m+m+1) v
theorem aux (a b k : Int) (m : Nat) (z w v : Nat → Int)
    (hk : k ≠ 0) (h : Survey a b m z w v) :
    Survey (k * a) (k * b) m z w v := by
  <<LEMMA>>
#print axioms aux
theorem claim (a b d e : Int) (m : Nat) (z w v : Nat → Int)
    (hb : 0 < b) (he : 0 < e) (hm : 2 ≤ m)
    (h1 : Survey a b m z w v) (h2 : Survey d e m z w v) :
    a * e = d * b := by
  <<CLAIM>>
#print axioms claim
