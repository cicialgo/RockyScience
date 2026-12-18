/- Early abstention for the same-paper retrieval rule.
   Only the implicit Lean Init library is used. No empirical labels enter this model. -/
set_option autoImplicit false
namespace PassageBound

variable {K : Nat} {P D S : Type}

/-- Scores are indexed by question and passage identity. The gap may vary by question. -/
abbrev Scores (K : Nat) (P S : Type) := Fin K → P → S

def Agrees (v : List P) (old new : Scores K P S) : Prop :=
  ∀ i p, p ∈ v → old i p = new i p

section Order
variable [LT S] [LE S] [Sub S]

/-- A strict leader with a sufficient gap against every competing passage. -/
def Winner (pool : List P) (s : Scores K P S) (gap : Fin K → S)
    (i : Fin K) (p : P) : Prop :=
  p ∈ pool ∧ ∀ r ∈ pool, r ≠ p → s i r < s i p ∧ gap i ≤ s i p - s i r

/-- A maximum rival suffices when raising the rival cannot widen the difference. -/
theorem top_two {v : List P} {s : Scores K P S} {gap : Fin K → S}
    {i : Fin K} {p r : P} (hp : p ∈ v) (hr : r ∈ v) (hne : r ≠ p)
    (second : ∀ t ∈ v, t ≠ p → s i t ≤ s i r)
    (lower : ∀ a b c d : S, a ≤ b → b < c → d ≤ c - b → a < c ∧ d ≤ c - a) :
    Winner v s gap i p ↔ s i r < s i p ∧ gap i ≤ s i p - s i r := by
  constructor
  · intro h
    exact h.2 r hr hne
  · intro h
    exact ⟨hp, fun t ht ne => lower _ _ _ _ (second t ht ne) h.1 h.2⟩

theorem integer_lower (a b c d : Int) (ab : a ≤ b) (bc : b < c) (h : d ≤ c - b) :
    a < c ∧ d ≤ c - a :=
  ⟨Int.lt_of_le_of_lt ab bc, Int.le_trans h (Int.sub_le_sub_left ab c)⟩

theorem unique [DecidableEq P] [Std.Asymm (α := S) (· < ·)]
    {v : List P} {s : Scores K P S} {gap : Fin K → S} {i : Fin K} {p r : P}
    (hp : Winner v s gap i p) (hr : Winner v s gap i r) : p = r := by
  by_cases h : p = r
  · exact h
  · exact False.elim (Std.Asymm.asymm _ _ (hr.2 p hp.1 h).1 (hp.2 r hr.1 (Ne.symm h)).1)

/-- A winner after expansion that was already visible must have won before expansion. -/
theorem restrict_winner {v f : List P} {s t : Scores K P S} {gap : Fin K → S}
    {i : Fin K} {p : P} (visible : v ⊆ f) (fixed : Agrees v s t)
    (seen : p ∈ v) (wins : Winner f t gap i p) : Winner v s gap i p := by
  refine ⟨seen, ?_⟩
  intro r hr ne
  rw [fixed i p seen, fixed i r hr]
  exact wins.2 r (visible hr) ne

/-- The ordered assignment is injective. No two questions share one passage. -/
def Joint (paper : P → D) (pool : List P) (s : Scores K P S) (gap : Fin K → S) : Prop :=
  ∃ d : D, ∃ pick : Fin K → P,
    (∀ i j, pick i = pick j → i = j) ∧
    ∀ i, paper (pick i) = d ∧ Winner pool s gap i (pick i)
end Order

section Count

/-- Count a duplicate-free list by erasing one matching entry at each step. -/
theorem length_bound {a b : List P} (nd : a.Nodup) (inc : a ⊆ b) :
    a.length ≤ b.length := by
  induction a generalizing b with
  | nil => exact Nat.zero_le _
  | cons x xs ih =>
    obtain ⟨fresh, tail⟩ := List.nodup_cons.mp nd
    have hx : x ∈ b := inc (List.mem_cons.mpr (.inl rfl))
    obtain ⟨left,right,rfl⟩ := List.append_of_mem hx
    have less : xs ⊆ left ++ right := by
      intro y hy
      rcases List.mem_append.mp (inc (List.mem_cons.mpr (.inr hy))) with hit | hit
      · exact List.mem_append.mpr (.inl hit)
      · rcases List.mem_cons.mp hit with eq | after
        · exact False.elim (fresh (eq ▸ hy))
        · exact List.mem_append.mpr (.inr after)
    have h := Nat.succ_le_succ (ih tail less)
    rw [List.length_append] at h
    rw [List.length_cons, List.length_append, List.length_cons]
    exact h

theorem distinct_slots {pick : Fin K → P} (inj : ∀ i j, pick i = pick j → i = j) :
    (List.ofFn pick).Nodup := by
  apply List.pairwise_iff_getElem.mpr
  intro i j hi hj lt
  rw [List.getElem_ofFn hi, List.getElem_ofFn hj]
  intro eq
  exact (Nat.ne_of_lt lt) (congrArg Fin.val (inj _ _ eq))
end Count

section Bound
variable [DecidableEq P] [DecidableEq D] [LT S] [LE S] [Sub S] [DecidableLT S] [DecidableLE S]

/-- Filter the passage identities, not the questions. Multiple slots with the same
    leader therefore contribute just one visible passage in a duplicate-free pool. -/
def leaders (paper : P → D) (d : D) (v : List P) (s : Scores K P S)
    (gap : Fin K → S) : List P :=
  v.filter fun p => decide (paper p = d) &&
    (List.finRange K).any fun i =>
      v.all fun y => decide (y ≠ p → s i y < s i p ∧ gap i ≤ s i p - s i y)

def rest (paper : P → D) (d : D) (u : List P) : List P :=
  u.filter fun p => decide (paper p = d)

def capacity (paper : P → D) (d : D) (v u : List P) (s : Scores K P S)
    (gap : Fin K → S) : Nat :=
  (leaders paper d v s gap).length + (rest paper d u).length

theorem mem_leaders {paper : P → D} {d : D} {v : List P} {s : Scores K P S}
    {gap : Fin K → S} {p : P} :
    p ∈ leaders paper d v s gap ↔ paper p = d ∧ ∃ i, Winner v s gap i p := by
  simp only [leaders, List.mem_filter, Bool.and_eq_true, decide_eq_true_eq,
             List.any_eq_true, List.all_eq_true, List.mem_finRange, true_and, Winner]
  constructor
  · rintro ⟨hv, hd, i, h⟩
    exact ⟨hd, i, hv, h⟩
  · rintro ⟨hd, i, hv, h⟩
    exact ⟨hv, hd, i, h⟩

omit [DecidableEq P] in
theorem mem_rest {paper : P → D} {d : D} {u : List P} {p : P} :
    p ∈ rest paper d u ↔ p ∈ u ∧ paper p = d := by
  simp [rest]

theorem leaders_distinct {v : List P} (nd : v.Nodup)
    (paper : P → D) (d : D) (s : Scores K P S) (gap : Fin K → S) :
    (leaders paper d v s gap).Nodup :=
  List.filter_sublist.nodup nd

theorem covered {paper : P → D} {d : D} {v u f : List P}
    {s t : Scores K P S} {gap : Fin K → S} {i : Fin K} {p : P}
    (kept : v ⊆ f) (known : f ⊆ v ++ u) (fixed : Agrees v s t)
    (owner : paper p = d) (win : Winner f t gap i p) :
    p ∈ leaders paper d v s gap ++ rest paper d u := by
  apply List.mem_append.mpr
  rcases List.mem_append.mp (known win.1) with seen | unread
  · exact .inl (mem_leaders.mpr ⟨owner, i, restrict_winner kept fixed seen win⟩)
  · exact .inr (mem_rest.mpr ⟨unread, owner⟩)

/-- Every successful completion needs at least K available passages in its own paper. -/
theorem capacity_needed {paper : P → D} {v u f : List P}
    {s t : Scores K P S} {gap : Fin K → S}
    (kept : v ⊆ f) (known : f ⊆ v ++ u) (fixed : Agrees v s t)
    (ok : Joint paper f t gap) :
    ∃ d, K ≤ capacity paper d v u s gap := by
  obtain ⟨d,pick,inj,all⟩ := ok
  refine ⟨d, ?_⟩
  have inc : List.ofFn pick ⊆ leaders paper d v s gap ++ rest paper d u := by
    intro p member
    obtain ⟨i,rfl⟩ := List.mem_ofFn.mp member
    exact covered kept known fixed (all i).1 (all i).2
  have h := length_bound (distinct_slots inj) inc
  rw [List.length_ofFn, List.length_append] at h
  exact h

/-- Safe negative decision for every score-preserving completion of any size. -/
theorem early_abstention {paper : P → D} {v u : List P}
    {s : Scores K P S} {gap : Fin K → S}
    (small : ∀ d, capacity paper d v u s gap < K) :
    ∀ (f : List P) (t : Scores K P S), v ⊆ f → f ⊆ v ++ u → Agrees v s t →
      ¬ Joint paper f t gap := by
  intro f t kept known fixed ok
  obtain ⟨d,h⟩ := capacity_needed kept known fixed ok
  exact Nat.not_lt_of_ge h (small d)


/-- An additional reading can only lower the upper bound. Here v',u' are the
    new visible and unread lists. No new passage may enter the candidate pool. -/
theorem capacity_nonincreasing {paper : P → D} {d : D} {v u v' u' : List P}
    {s t : Scores K P S} {gap : Fin K → S}
    (distinct : (v' ++ u').Nodup)
    (kept : v ⊆ v') (known : v' ⊆ v ++ u) (remaining : u' ⊆ u)
    (fixed : Agrees v s t) :
    capacity paper d v' u' t gap ≤ capacity paper d v u s gap := by
  have sub : (leaders paper d v' t gap ++ rest paper d u').Sublist (v' ++ u') :=
    List.filter_sublist.append List.filter_sublist
  have inc : leaders paper d v' t gap ++ rest paper d u' ⊆
      leaders paper d v s gap ++ rest paper d u := by
    intro p member
    rcases List.mem_append.mp member with leader | unseen
    · obtain ⟨hd,i,win⟩ := mem_leaders.mp leader
      exact covered kept known fixed hd win
    · obtain ⟨hu,hd⟩ := mem_rest.mp unseen
      exact List.mem_append.mpr (.inr (mem_rest.mpr ⟨remaining hu,hd⟩))
  have h := length_bound (sub.nodup distinct) inc
  rw [List.length_append, List.length_append] at h
  exact h
end Bound


section Sharp
/- Tightness requires freely assignable scores for every unread pair.
   Int is used here so there is always room above and below the visible scores. -/

private theorem key_unique {A B : Type} {key : A → B} {l : List A}
    (nd : (l.map key).Nodup) {x y : A} (hx : x ∈ l) (hy : y ∈ l)
    (h : key x = key y) : x = y := by
  induction l with
  | nil => exact False.elim (List.not_mem_nil hx)
  | cons a l ih =>
    rw [List.map_cons, List.nodup_cons] at nd
    rcases List.mem_cons.mp hx with ex | tx
    · subst x
      rcases List.mem_cons.mp hy with ey | ty
      · exact ey.symm
      · exact False.elim (nd.1 (List.mem_map.mpr ⟨y,ty,h.symm⟩))
    · rcases List.mem_cons.mp hy with ey | ty
      · subst y
        exact False.elim (nd.1 (List.mem_map.mpr ⟨x,tx,h⟩))
      · exact ih nd.2 tx ty

private theorem finite_choice {A : Type} (R : Fin K → A → Prop)
    (all : ∀ i, ∃ p, R i p) : ∃ f : Fin K → A, ∀ i, R i (f i) := by
  induction K with
  | zero => exact ⟨Fin.elim0, fun i => Fin.elim0 i⟩
  | succ n ih =>
    obtain ⟨x,hx⟩ := all 0
    obtain ⟨f,hf⟩ := ih (fun j => R j.succ) (fun j => all j.succ)
    refine ⟨Fin.cases x f, ?_⟩
    intro i
    cases i using Fin.cases with
    | zero => exact hx
    | succ j => exact hf j

variable [DecidableEq P]

/-- Reserve one distinct question for each visible winner of this paper. -/
private theorem reserve {v : List P} {s : Scores K P Int} {gap : Fin K → Int}
    {a : List P} (nd : a.Nodup) (ok : ∀ p ∈ a, ∃ i, Winner v s gap i p) :
    ∃ pairs : List (Fin K × P), pairs.map Prod.snd = a ∧
      (pairs.map Prod.fst).Nodup ∧ ∀ z ∈ pairs, Winner v s gap z.1 z.2 := by
  induction a with
  | nil => exact ⟨[],rfl,List.nodup_nil,fun z hz => False.elim (List.not_mem_nil hz)⟩
  | cons p a ih =>
    obtain ⟨fresh,tail⟩ := List.nodup_cons.mp nd
    obtain ⟨i,win⟩ := ok p (List.mem_cons.mpr (.inl rfl))
    obtain ⟨l,values,used,proof⟩ :=
      ih tail (fun x hx => ok x (List.mem_cons.mpr (.inr hx)))
    refine ⟨(i,p)::l, ?_, ?_, ?_⟩
    · rw [List.map_cons, values]
    · rw [List.map_cons, List.nodup_cons]
      refine ⟨?_, used⟩
      intro h
      obtain ⟨⟨j,q⟩,member,eq⟩ := List.mem_map.mp h
      change j = i at eq
      subst j
      letI : Std.Asymm (α := Int) (· < ·) := ⟨fun _ _ => Int.lt_asymm⟩
      have peq : p = q := unique win (proof _ member)
      exact fresh (values ▸ List.mem_map.mpr ⟨(i,q),member,peq.symm⟩)
    · intro z hz
      rcases List.mem_cons.mp hz with h | h
      · exact h ▸ win
      · exact proof _ h

private def ceiling (f : P → Int) : List P → Int
  | [] => 0
  | x::l => max (f x) (ceiling f l)

omit [DecidableEq P] in
private theorem below {f : P → Int} {p : P} {v : List P} (h : p ∈ v) :
    f p ≤ ceiling f v := by
  induction v with
  | nil => exact False.elim (List.not_mem_nil h)
  | cons x xs ih =>
    rw [ceiling]
    rcases List.mem_cons.mp h with eq | h
    · subst x
      exact Int.le_max_left _ _
    · exact Int.le_trans (ih h) (Int.le_max_right _ _)

/-- Promote an unused passage or preserve an assigned visible winner. -/
private theorem realize {v u : List P} {s : Scores K P Int} {gap : Fin K → Int}
    {pick : Fin K → P}
    (options : ∀ i, Winner v s gap i (pick i) ∨ (pick i ∈ u ∧ pick i ∉ v)) :
    ∃ t, Agrees v s t ∧ ∀ i, Winner (v ++ u) t gap i (pick i) := by
  let width := fun i => max (1 : Int) (gap i)
  have pos : ∀ i, 0 < width i := fun i => Int.lt_of_lt_of_le (by decide : (0:Int)<1) (Int.le_max_left _ _)
  have enough : ∀ i, gap i ≤ width i := fun _ => Int.le_max_right _ _
  let t : Scores K P Int := fun i p =>
    if p ∈ v then s i p else
      if pick i ∈ v then s i (pick i) - width i else
        if p = pick i then width i + ceiling (s i) v else ceiling (s i) v
  have agree : Agrees v s t := by
    intro i p hp
    simp [t,hp]
  refine ⟨t, agree, ?_⟩
  intro i
  rcases options i with old | ⟨hu,hv⟩
  · refine ⟨List.mem_append.mpr (.inl old.1), ?_⟩
    intro r _ ne
    by_cases seen : r ∈ v
    · rw [← agree i r seen, ← agree i _ old.1]
      exact old.2 r seen ne
    · have low : t i r = s i (pick i) - width i := by simp [t,seen,old.1]
      rw [low, ← agree i _ old.1, Int.sub_sub_self]
      exact ⟨Int.sub_lt_self _ (pos i), enough i⟩
  · refine ⟨List.mem_append.mpr (.inr hu), ?_⟩
    intro r _ ne
    have high : t i (pick i) = width i + ceiling (s i) v := by simp [t,hv]
    have low : t i r ≤ ceiling (s i) v := by
      by_cases seen : r ∈ v
      · rw [← agree i r seen]
        exact below seen
      · simp [t,seen,hv,ne]
    rw [high]
    refine integer_lower _ _ _ _ low ?_ ?_
    · rw [Int.add_comm]
      exact Int.lt_add_of_pos_right _ (pos i)
    · rw [Int.add_sub_cancel]
      exact enough i


variable [DecidableEq D]

/-- For distinct passage IDs and free integer scores, the bound is attainable.
    Assign the remaining questions to a prefix of this paper's unread passages. -/
theorem capacity_sufficient {paper : P → D} {d : D} {v u : List P}
    {s : Scores K P Int} {gap : Fin K → Int}
    (nd : (v ++ u).Nodup) (room : K ≤ capacity paper d v u s gap) :
    ∃ t, Agrees v s t ∧ Joint paper (v ++ u) t gap := by
  let A := leaders paper d v s gap
  let B := rest paper d u
  have sub : (A ++ B).Sublist (v ++ u) := List.filter_sublist.append List.filter_sublist
  have uniqueA : A.Nodup := (List.nodup_append.mp (sub.nodup nd)).1
  obtain ⟨pairs,values,fresh,hits⟩ := reserve (v:=v) (s:=s) (gap:=gap) uniqueA
    (fun _ hp => (mem_leaders.mp hp).2)
  let used := pairs.map Prod.fst
  let left := (List.finRange K).filter fun i => decide (i ∉ used)
  have hleft : ∀ i, i ∈ left ↔ i ∉ used := by
    intro i
    simp [left, List.mem_finRange]
  have all_nd : (List.finRange K).Nodup :=
    distinct_slots (pick := fun i => i) (fun _ _ h => h)
  have marked : (used ++ left).Nodup := by
    refine List.nodup_append.mpr ⟨fresh, List.filter_sublist.nodup all_nd, ?_⟩
    intro i hi j hj eq
    subst j
    exact (hleft _).mp hj hi
  have count := length_bound (b := List.finRange K) marked (fun ⦃i⦄ _ => List.mem_finRange i)
  have same : used.length = A.length := by
    rw [← values]
    simp only [used, List.length_map]
  rw [List.length_append, same, List.length_finRange] at count
  have enough : left.length ≤ B.length :=
    Nat.le_of_add_le_add_left (Nat.le_trans count room)
  let extra := B.take left.length
  have size : extra.length = left.length := List.length_take_of_le enough
  let more := left.zip extra
  have questions : more.map Prod.fst = left := List.map_fst_zip (Nat.le_of_eq size.symm)
  have answers : more.map Prod.snd = extra := List.map_snd_zip (Nat.le_of_eq size)
  let plan := pairs ++ more
  have separate : (plan.map Prod.snd).Nodup := by
    change ((pairs ++ more).map Prod.snd).Nodup
    rw [List.map_append, values, answers]
    have fewer : (A ++ extra).Sublist (A ++ B) :=
      (List.Sublist.refl A).append (List.take_sublist _ _)
    exact (fewer.trans sub).nodup nd
  have complete : ∀ i : Fin K, ∃ p : P, (i,p) ∈ plan := by
    intro i
    have hit : i ∈ plan.map Prod.fst := by
      change i ∈ (pairs ++ more).map Prod.fst
      rw [List.map_append, questions]
      apply List.mem_append.mpr
      by_cases h : i ∈ used
      · exact .inl h
      · exact .inr ((hleft i).mpr h)
    obtain ⟨⟨j,p⟩,h,eq⟩ := List.mem_map.mp hit
    change j = i at eq
    subst j
    exact ⟨p,h⟩
  obtain ⟨pick,hpick⟩ := finite_choice (fun i p => (i,p) ∈ plan) complete
  have distinct : ∀ i j, pick i = pick j → i = j := by
    intro i j eq
    exact congrArg Prod.fst (key_unique separate (hpick i) (hpick j) eq)
  have data : ∀ i, paper (pick i) = d ∧
      (Winner v s gap i (pick i) ∨ (pick i ∈ u ∧ pick i ∉ v)) := by
    intro i
    rcases List.mem_append.mp (hpick i) with h | h
    · have usedHere : pick i ∈ A := by
        rw [← values]
        exact List.mem_map.mpr ⟨(i,pick i),h,rfl⟩
      exact ⟨(mem_leaders.mp usedHere).1,.inl (hits _ h)⟩
    · have unseen : pick i ∈ extra := by
        rw [← answers]
        exact List.mem_map.mpr ⟨(i,pick i),h,rfl⟩
      have within : pick i ∈ B := (List.take_sublist _ _).subset unseen
      obtain ⟨hu,owner⟩ := mem_rest.mp within
      exact ⟨owner,.inr ⟨hu,fun hv => (List.nodup_append.mp nd).2.2 _ hv _ hu rfl⟩⟩
  obtain ⟨t,agree,wins⟩ := realize (fun i => (data i).2)
  exact ⟨t,agree,d,pick,distinct,fun i => ⟨(data i).1,wins i⟩⟩

/-- A positive completion exists exactly when at least one paper has enough capacity. -/
theorem possible_iff {paper : P → D} {v u : List P} {s : Scores K P Int}
    {gap : Fin K → Int} (nd : (v ++ u).Nodup) :
    (∃ t, Agrees v s t ∧ Joint paper (v ++ u) t gap) ↔
      ∃ d, K ≤ capacity paper d v u s gap := by
  constructor
  · rintro ⟨t,agree,ok⟩
    exact capacity_needed (List.subset_append_left _ _) (List.Subset.refl _) agree ok
  · rintro ⟨d,room⟩
    exact capacity_sufficient nd room
end Sharp


namespace Examples
def origin : Nat → Unit := fun _ => ()
def cutoff : Fin 2 → Int := fun _ => 1
def unchanged : Scores 2 Nat Int := fun _ p => if p = 0 then 4 else if p = 1 then 3 else 0
def extension : Scores 2 Nat Int := fun i p =>
  if i.val = 1 ∧ p = 2 then 6 else unchanged i p

/-- The same observed prefix can lead to either fixed-score decision. -/
theorem same_prefix :
    capacity origin () [0,1] [2] unchanged cutoff = 2 ∧
    Agrees [0,1] unchanged extension ∧
    Joint origin [0,1,2] extension cutoff ∧
    ¬ Joint origin [0,1,2] unchanged cutoff := by
  refine ⟨by decide, ?_, ?_, ?_⟩
  · intro i p hp
    simp only [List.mem_cons, List.not_mem_nil, or_false] at hp
    rcases hp with rfl | rfl <;> simp [extension]
  · refine ⟨(), fun i => 2*i.val, ?_, ?_⟩
    · decide
    · intro i
      have hi : i = 0 ∨ i = 1 := (by decide : ∀ j : Fin 2, j = 0 ∨ j = 1) i
      rcases hi with rfl | rfl <;>
        simp [Winner, origin, extension, unchanged, cutoff]
  · have small : ∀ d, capacity origin d [0,1,2] [] unchanged cutoff < 2 := by
      intro d
      cases d
      decide
    exact early_abstention small _ _ (List.Subset.refl _) (by simp) (fun _ _ _ => rfl)

/-- If old scores can be changed, a previously blocked paper can gain a joint winner. -/
theorem rescored :
    capacity origin () [0,1,2] [3] (fun _ _ => 0) cutoff < 2 ∧
    Joint origin [0,1,2,3] extension cutoff := by
  refine ⟨by decide, (), fun i => 2*i.val, ?_, ?_⟩
  · decide
  · intro i
    have hi : i = 0 ∨ i = 1 := (by decide : ∀ j : Fin 2, j = 0 ∨ j = 1) i
    rcases hi with rfl | rfl <;>
      simp [Winner, origin, extension, unchanged, cutoff]
end Examples

end PassageBound

#print axioms PassageBound.top_two
#print axioms PassageBound.integer_lower
#print axioms PassageBound.unique
#print axioms PassageBound.restrict_winner
#print axioms PassageBound.length_bound
#print axioms PassageBound.distinct_slots
#print axioms PassageBound.mem_leaders
#print axioms PassageBound.mem_rest
#print axioms PassageBound.leaders_distinct
#print axioms PassageBound.covered
#print axioms PassageBound.capacity_needed
#print axioms PassageBound.early_abstention
#print axioms PassageBound.capacity_nonincreasing
#print axioms PassageBound.Examples.same_prefix
#print axioms PassageBound.Examples.rescored
#print axioms PassageBound.capacity_sufficient
#print axioms PassageBound.possible_iff
