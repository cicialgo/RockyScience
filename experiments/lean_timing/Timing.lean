import Init

/- Feedback schedules for a finite, deterministic experiment.
   The transcript records settings and readings, without batch delimiters. -/
namespace Feedback

variable {A Y H D : Type} {s t u : List Nat}

inductive Plan (A Y : Type) : List Nat → Type where
  | done : Plan A Y []
  | ask {n : Nat} {s : List Nat} (xs : List A) (size : xs.length = n)
      (next : List Y → Plan A Y s) : Plan A Y (n :: s)

def collect (f : A → Y) (xs : List A) : List (A × Y) :=
  xs.map (fun x => (x, f x))

def run (f : A → Y) : {s : List Nat} → Plan A Y s → List (A × Y)
  | _, .done => []
  | _, .ask xs _ k => collect f xs ++ run f (k (xs.map f))

/-- A structural witness with arbitrary prefix, suffix and repeated splits. -/
inductive Refine : List Nat → List Nat → Type where
  | same (s : List Nat) : Refine s s
  | split (m n : Nat) (s : List Nat) : Refine ((m + n) :: s) (m :: n :: s)
  | under (m : Nat) {s t : List Nat} (r : Refine s t) : Refine (m :: s) (m :: t)
  | chain {s t u : List Nat} (r : Refine s t) (q : Refine t u) : Refine s u

theorem budget (r : Refine s t) : s.sum = t.sum := by
  induction r with
  | same => rfl
  | split => rw [List.sum_cons, List.sum_cons, List.sum_cons, Nat.add_assoc]
  | under _ _ ih => rw [List.sum_cons, List.sum_cons, ih]
  | chain _ _ h g => exact h.trans g

def fixedToEarly : Refine [3] [1,2] := .split 1 2 []
def fixedToLate : Refine [3] [2,1] := .split 2 1 []
def earlyToSequential : Refine [1,2] [1,1,1] := .under 1 (.split 1 1 [])
def lateToSequential : Refine [2,1] [1,1,1] := .split 1 1 [1]
def fixedToSequential : Refine [3] [1,1,1] := .chain fixedToEarly earlyToSequential

private theorem joined (f : A → Y) (l r : List A) :
    (l ++ r).map f = l.map f ++ r.map f := by
  induction l with
  | nil => rfl
  | cons a l ih => exact congrArg (List.cons (f a)) ih

private theorem assoc (l r v : List A) : (l ++ r) ++ v = l ++ (r ++ v) := by
  induction l with
  | nil => rfl
  | cons a l ih => exact congrArg (List.cons a) ih

private theorem sizeTake {m : Nat} {xs : List A} (h : m ≤ xs.length) :
    (xs.take m).length = m := by
  induction m generalizing xs with
  | zero => rfl
  | succ m ih =>
    cases xs with
    | nil => exact False.elim (Nat.not_succ_le_zero _ h)
    | cons a xs => exact congrArg Nat.succ (ih (Nat.le_of_succ_le_succ h))

private theorem sizeDrop {m n : Nat} {xs : List A} (h : xs.length = m+n) :
    (xs.drop m).length = n := by
  induction m generalizing xs with
  | zero => rw [Nat.zero_add] at h; exact h
  | succ m ih =>
    rw [Nat.succ_add] at h
    cases xs with
    | nil => exact False.elim (Nat.noConfusion h)
    | cons a xs => exact ih (Nat.succ.inj h)

/-- At a new decision boundary, schedule the original suffix unchanged.
    Feed concatenated observations into the original continuation. -/
def embed {s t : List Nat} : Refine s t → Plan A Y s → Plan A Y t
  | .same _, p => p
  | .split m n _, .ask xs h k =>
      .ask (xs.take m) (sizeTake (h ▸ Nat.le_add_right m n))
        (fun left => .ask (xs.drop m)
          (sizeDrop h)
          (fun right => k (left ++ right)))
  | .under _ r, .ask xs h k => .ask xs h (fun ys => embed r (k ys))
  | .chain r q, p => embed q (embed r p)

theorem sameTrace (r : Refine s t) (p : Plan A Y s) (f : A → Y) :
    run f (embed r p) = run f p := by
  induction r with
  | same => rfl
  | split m n s =>
    cases p with
    | ask xs h k =>
      rw [embed, run, run, run, ← joined, List.take_append_drop, ← assoc]
      unfold collect
      rw [← joined, List.take_append_drop]
  | under m r ih =>
    cases p with
    | ask xs h k => rw [embed, run, run, ih]
  | chain r q ih iq => rw [embed, iq, ih]

private theorem pay (f : A → Y) (xs : List A) (ys : List (A × Y)) :
    (collect f xs ++ ys).length = xs.length + ys.length := by
  induction xs with
  | nil => exact (Nat.zero_add _).symm
  | cons x xs ih =>
    rw [List.length_cons, Nat.succ_add]
    exact congrArg Nat.succ ih

theorem usesBudget (f : A → Y) (p : Plan A Y s) :
    (run f p).length = s.sum := by
  induction p with
  | done => rfl
  | ask xs h k ih => rw [run, pay, ih, h, List.sum_cons]

def Legal (obs : H → A → Y) (p : Plan A Y s) : Prop :=
  ∀ h, ((run (obs h) p).map Prod.fst).Nodup

theorem preserve (obs : H → A → Y) (r : Refine s t) {p : Plan A Y s}
    (valid : Legal obs p) : Legal obs (embed r p) := by
  intro h
  rw [sameTrace]
  exact valid h

def transcript (obs : H → A → Y) (p : Plan A Y s) (h : H) := run (obs h) p

theorem sameDecision (obs : H → A → Y) (r : Refine s t) (p : Plan A Y s)
    (dec : List (A × Y) → D) (h : H) :
    dec (transcript obs (embed r p) h) = dec (transcript obs p h) :=
  congrArg dec (sameTrace r p (obs h))

def total (f : H → Nat) : List H → Nat
  | [] => 0
  | h :: hs => f h + total f hs

theorem totalEq (hs : List H) {f g : H → Nat} (eq : ∀ h, f h = g h) :
    total f hs = total g hs := by
  induction hs with
  | nil => rfl
  | cons h hs ih => rw [total, total, eq h, ih]

def single [DecidableEq H] [DecidableEq D] (f : H → D) (h : H) : List H → Bool
  | [] => true
  | x :: xs => (decide (x = h) || decide (f x ≠ f h)) && single f h xs

theorem singleEq [DecidableEq H] [DecidableEq D] {f g : H → D}
    (eq : ∀ h, f h = g h) (h : H) (hs : List H) :
    single f h hs = single g h hs := by
  induction hs with
  | nil => rfl
  | cons x xs ih => rw [single, single, eq x, eq h, ih]

def count [DecidableEq H] [DecidableEq D] (hs : List H) (f : H → D) :=
  total (fun h => (single f h hs).toNat) hs

def risk (hs : List H) (obs : H → A → Y) (loss : H → D → Nat)
    (p : Plan A Y s) (dec : List (A × Y) → D) :=
  total (fun h => loss h (dec (transcript obs p h))) hs

theorem sameRisk (hs : List H) (obs : H → A → Y) (loss : H → D → Nat)
    (r : Refine s t) (p : Plan A Y s) (dec : List (A × Y) → D) :
    risk hs obs loss (embed r p) dec = risk hs obs loss p dec :=
  totalEq hs (fun h => congrArg (loss h) (sameDecision obs r p dec h))

def MinRisk (hs : List H) (obs : H → A → Y) (loss : H → D → Nat)
    (s : List Nat) (v : Nat) : Prop :=
  (∃ (p : Plan A Y s) (dec : List (A × Y) → D), Legal obs p ∧ risk hs obs loss p dec = v) ∧
  ∀ (p : Plan A Y s) dec, Legal obs p → v ≤ risk hs obs loss p dec

theorem risk_nonincrease (hs : List H) (obs : H → A → Y) (loss : H → D → Nat)
    (r : Refine s t) {v w : Nat} (old : MinRisk hs obs loss s v)
    (new : MinRisk hs obs loss t w) : w ≤ v := by
  obtain ⟨p,dec,hp,e⟩ := old.1
  have he := sameRisk hs obs loss r p dec
  exact (he.trans e) ▸ new.2 (embed r p) dec (preserve obs r hp)

variable [DecidableEq H] [DecidableEq A] [DecidableEq Y]

theorem sameCount (hs : List H) (obs : H → A → Y) (r : Refine s t) (p : Plan A Y s) :
    count hs (transcript obs (embed r p)) = count hs (transcript obs p) := by
  have ht : ∀ h, transcript obs (embed r p) h = transcript obs p h :=
    fun h => sameTrace r p (obs h)
  exact totalEq hs (fun h => congrArg Bool.toNat (singleEq ht h hs))

def Best (hs : List H) (obs : H → A → Y) (s : List Nat) (v : Nat) : Prop :=
  (∃ p : Plan A Y s, Legal obs p ∧ count hs (transcript obs p) = v) ∧
  ∀ p : Plan A Y s, Legal obs p → count hs (transcript obs p) ≤ v

theorem count_nondec (hs : List H) (obs : H → A → Y) (r : Refine s t)
    {v w : Nat} (old : Best hs obs s v) (new : Best hs obs t w) : v ≤ w := by
  obtain ⟨p,hp,e⟩ := old.1
  have he := sameCount hs obs r p
  exact (he.trans e) ▸ new.2 (embed r p) (preserve obs r hp)

namespace Examples
set_option maxHeartbeats 6400000
set_option maxRecDepth 4096

inductive Action | u0 | u1 | u2 | u3 | u4 deriving DecidableEq
inductive State | v0 | v1 | v2 | v3 | v4 | v5 deriving DecidableEq
open Action State
abbrev Policy := Plan Action Bool
def states : List State := [v0,v1,v2,v3,v4,v5]

/- Closed enumerations with explicit coverage. Each branch is checked by
   reduction of finite propositions within Lean. -/
instance allAction (P : Action → Prop) [∀ i, Decidable (P i)] :
    Decidable (∀ i, P i) :=
  if h : P u0 ∧ P u1 ∧ P u2 ∧ P u3 ∧ P u4 then
    .isTrue (fun
      | u0 => h.1
      | u1 => h.2.1
      | u2 => h.2.2.1
      | u3 => h.2.2.2.1
      | u4 => h.2.2.2.2)
  else .isFalse (fun f => h ⟨f u0, f u1, f u2, f u3, f u4⟩)

instance allState (P : State → Prop) [∀ i, Decidable (P i)] :
    Decidable (∀ i, P i) :=
  if h : P v0 ∧ P v1 ∧ P v2 ∧ P v3 ∧ P v4 ∧ P v5 then
    .isTrue (fun
      | v0 => h.1
      | v1 => h.2.1
      | v2 => h.2.2.1
      | v3 => h.2.2.2.1
      | v4 => h.2.2.2.2.1
      | v5 => h.2.2.2.2.2)
  else .isFalse (fun f => h ⟨f v0, f v1, f v2, f v3, f v4, f v5⟩)

instance someState (P : State → Prop) [∀ i, Decidable (P i)] :
    Decidable (∃ i, P i) :=
  if h0 : P v0 then .isTrue ⟨v0,h0⟩ else
  if h1 : P v1 then .isTrue ⟨v1,h1⟩ else
  if h2 : P v2 then .isTrue ⟨v2,h2⟩ else
  if h3 : P v3 then .isTrue ⟨v3,h3⟩ else
  if h4 : P v4 then .isTrue ⟨v4,h4⟩ else
  if h5 : P v5 then .isTrue ⟨v5,h5⟩ else
    .isFalse (fun
      | ⟨v0,h⟩ => h0 h
      | ⟨v1,h⟩ => h1 h
      | ⟨v2,h⟩ => h2 h
      | ⟨v3,h⟩ => h3 h
      | ⟨v4,h⟩ => h4 h
      | ⟨v5,h⟩ => h5 h)

def row (a b c d e : Bool) : Action → Bool
  | u0 => a
  | u1 => b
  | u2 => c
  | u3 => d
  | u4 => e

def earlyTable : State → Action → Bool
  | v0 => row false false false false false
  | v1 => row false false true  false false
  | v2 => row false false true  true  false
  | v3 => row false false true  false true
  | v4 => row false true  true  false true
  | v5 => row true  true  true  false true

def lateTable : State → Action → Bool
  | v0 => row false false false false false
  | v1 => row true  false false false false
  | v2 => row false true  false false true
  | v3 => row false false true  false false
  | v4 => row true  false false true  true
  | v5 => row false true  false true  false

theorem states_all : ∀ i : State, i ∈ states := by
  intro i
  cases i
  · exact .head _
  · exact .tail _ (.head _)
  · exact .tail _ (.tail _ (.head _))
  · exact .tail _ (.tail _ (.tail _ (.head _)))
  · exact .tail _ (.tail _ (.tail _ (.tail _ (.head _))))
  · exact .tail _ (.tail _ (.tail _ (.tail _ (.tail _ (.head _)))))

theorem states_distinct : states.Nodup := by decide

theorem totalLe (xs : List State) {f g : State → Nat} (h : ∀ i, f i ≤ g i) :
    total f xs ≤ total g xs := by
  induction xs with
  | nil => exact Nat.le_refl 0
  | cons i xs ih => exact Nat.add_le_add (h i) ih

theorem bound [DecidableEq D] (f : State → D) : count states f ≤ 6 := by
  have h : ∀ i, (single f i states).toNat ≤ 1 := by
    intro i
    cases single f i states <;> decide
  exact totalLe (g := fun _ => 1) states h

theorem miss [DecidableEq D] (f : State → D) (i j : State)
    (ne : i ≠ j) (eq : f i = f j) (xs : List State) (mem : i ∈ xs) :
    single f j xs = false := by
  induction mem with
  | head =>
    rw [single, decide_eq_false ne, decide_eq_false (fun bad => bad eq)]
    rfl
  | tail a m ih =>
    rw [single, ih]
    exact Bool.and_false _

def upper (i j k : State) := if k = i ∨ k = j then 0 else 1

theorem atMostFour : ∀ i j : State, i ≠ j → total (upper i j) states ≤ 4 := by decide

theorem collision [DecidableEq D] (f : State → D) (i j : State)
    (ne : i ≠ j) (eq : f i = f j) : count states f ≤ 4 := by
  refine Nat.le_trans (totalLe states ?_) (atMostFour i j ne)
  intro k
  unfold upper
  by_cases h : k = i ∨ k = j
  · rw [if_pos h]
    rcases h with rfl | rfl
    · rw [miss f j k (Ne.symm ne) eq.symm states (states_all j)]
      exact Nat.le_refl _
    · rw [miss f i k ne eq states (states_all i)]
      exact Nat.le_refl _
  · rw [if_neg h]
    cases single f k states <;> decide

def earlyExample : Policy [1,2] :=
  .ask [u4] rfl (fun ys => if ys == [true] then .ask [u0,u1] rfl (fun _ => .done)
                           else .ask [u2,u3] rfl (fun _ => .done))

def lateExample : Policy [2,1] :=
  .ask [u0,u1] rfl (fun ys => if ys == [false,false] then .ask [u2] rfl (fun _ => .done)
                             else .ask [u3] rfl (fun _ => .done))

theorem earlyPerfect : Best states earlyTable [1,2] 6 := by
  refine ⟨⟨earlyExample, ?_, ?_⟩, fun p _ => bound _⟩
  · unfold Legal; decide
  · decide

theorem latePerfect : Best states lateTable [2,1] 6 := by
  refine ⟨⟨lateExample, ?_, ?_⟩, fun p _ => bound _⟩
  · unfold Legal; decide
  · decide

/-- For each initial pair there is a reading at which every possible final
    sensor leaves two distinct states tied. Repeats are allowed in this bound. -/
theorem trapLate : ∀ a b : Action, ∃ x y : Bool, ∀ c : Action, ∃ i j : State,
    i ≠ j ∧ earlyTable i a = x ∧ earlyTable j a = x ∧
    earlyTable i b = y ∧ earlyTable j b = y ∧ earlyTable i c = earlyTable j c := by
  decide

/-- For every first sensor, the false branch defeats any subsequent pair. -/
theorem trapEarly : ∀ a b c : Action, ∃ i j : State,
    i ≠ j ∧ lateTable i a = false ∧ lateTable j a = false ∧
    lateTable i b = lateTable j b ∧ lateTable i c = lateTable j c := by
  decide

theorem endRun (f : Action → Bool) (p : Policy []) : run f p = [] := by
  cases p
  rfl

theorem one {xs : List Action} (h : xs.length = 1) : ∃ a, xs = [a] := by
  cases xs with
  | nil => exact False.elim (Nat.noConfusion h)
  | cons a l =>
    cases l with
    | nil => exact ⟨a,rfl⟩
    | cons b l => exact False.elim (Nat.noConfusion (Nat.succ.inj h))

theorem two {xs : List Action} (h : xs.length = 2) : ∃ a b, xs = [a,b] := by
  cases xs with
  | nil => exact False.elim (Nat.noConfusion h)
  | cons a l =>
    obtain ⟨b,rfl⟩ := one (Nat.succ.inj h)
    exact ⟨a,b,rfl⟩

theorem lateBound (p : Policy [2,1]) : count states (transcript earlyTable p) ≤ 4 := by
  cases p with
  | ask xs hx k =>
    obtain ⟨a,b,rfl⟩ := two hx
    obtain ⟨x,y,trap⟩ := trapLate a b
    generalize h : k [x,y] = second
    cases second with
    | ask ys hy l =>
      obtain ⟨c,rfl⟩ := one hy
      obtain ⟨i,j,ne,hi,hj,hi',hj',last⟩ := trap c
      refine collision _ i j ne ?_
      let f := earlyTable
      change [(a,f i a),(b,f i b)] ++ run (f i) (k [f i a,f i b]) =
             [(a,f j a),(b,f j b)] ++ run (f j) (k [f j a,f j b])
      unfold f
      rw [hi,hi',hj,hj',h,run,run,endRun,endRun]
      unfold collect
      rw [List.map_cons, List.map_cons, last, List.map_nil, List.map_nil]

theorem earlyBound (p : Policy [1,2]) : count states (transcript lateTable p) ≤ 4 := by
  cases p with
  | ask xs hx k =>
    obtain ⟨a,rfl⟩ := one hx
    generalize h : k [false] = second
    cases second with
    | ask ys hy l =>
      obtain ⟨b,c,rfl⟩ := two hy
      obtain ⟨i,j,ne,hi,hj,hb,hc⟩ := trapEarly a b c
      refine collision _ i j ne ?_
      let f := lateTable
      change [(a,f i a)] ++ run (f i) (k [f i a]) =
             [(a,f j a)] ++ run (f j) (k [f j a])
      unfold f
      rw [hi,hj,h,run,run,endRun,endRun]
      unfold collect
      rw [List.map_cons, List.map_cons, List.map_cons, List.map_cons, hb, hc, List.map_nil, List.map_nil]

def lateFour : Policy [2,1] :=
  .ask [u3,u4] rfl (fun ys => if ys == [false,true] then .ask [u1] rfl (fun _ => .done)
                             else .ask [u2] rfl (fun _ => .done))

def earlyFour : Policy [1,2] :=
  .ask [u0] rfl (fun _ => .ask [u1,u3] rfl (fun _ => .done))

theorem lateLimited : Best states earlyTable [2,1] 4 := by
  refine ⟨⟨lateFour, ?_, ?_⟩, fun p _ => lateBound p⟩
  · unfold Legal; decide
  · decide

theorem earlyLimited : Best states lateTable [1,2] 4 := by
  refine ⟨⟨earlyFour, ?_, ?_⟩, fun p _ => earlyBound p⟩
  · unfold Legal; decide
  · decide

theorem sequentialPerfect {obs : State → Action → Bool}
    (r : Refine s [1,1,1]) (best : Best states obs s 6) : Best states obs [1,1,1] 6 := by
  obtain ⟨p,hp,v⟩ := best.1
  exact ⟨⟨embed r p, preserve obs r hp, (sameCount states obs r p).trans v⟩, fun p _ => bound _⟩

theorem bothSequential :
    Best states earlyTable [1,1,1] 6 ∧ Best states lateTable [1,1,1] 6 :=
  ⟨sequentialPerfect earlyToSequential earlyPerfect, sequentialPerfect lateToSequential latePerfect⟩

theorem incomparable :
    (Best states earlyTable [1,2] 6 ∧ Best states earlyTable [2,1] 4) ∧
    (Best states lateTable [1,2] 4 ∧ Best states lateTable [2,1] 6) :=
  ⟨⟨earlyPerfect,lateLimited⟩,⟨earlyLimited,latePerfect⟩⟩

end Examples

#print axioms budget
#print axioms usesBudget
#print axioms sameTrace
#print axioms preserve
#print axioms sameDecision
#print axioms sameRisk
#print axioms sameCount
#print axioms risk_nonincrease
#print axioms count_nondec
#print axioms Examples.states_all
#print axioms Examples.states_distinct
#print axioms Examples.trapLate
#print axioms Examples.trapEarly
#print axioms Examples.incomparable
#print axioms Examples.bothSequential

end Feedback
