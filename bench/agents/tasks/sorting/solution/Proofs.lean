def place (x : Nat) : List Nat → List Nat
  | [] => [x]
  | y :: ys => if x ≤ y then x :: y :: ys else y :: place x ys

def sortList : List Nat → List Nat
  | [] => []
  | x :: xs => place x (sortList xs)

inductive Sorted : List Nat → Prop
  | nil : Sorted []
  | single (x : Nat) : Sorted [x]
  | cons (x y : Nat) (ys : List Nat) : x ≤ y → Sorted (y :: ys) → Sorted (x :: y :: ys)

theorem place_head (x y : Nat) (ys : List Nat) :
    ∃ z rest, place x (y :: ys) = z :: rest ∧ (z = x ∨ z = y) := by
  simp only [place]
  split
  · exact ⟨x, y :: ys, rfl, Or.inl rfl⟩
  · exact ⟨y, place x ys, rfl, Or.inr rfl⟩

theorem place_sorted (x : Nat) (l : List Nat) (h : Sorted l) : Sorted (place x l) := by
  induction h with
  | nil => exact Sorted.single x
  | single y =>
    simp only [place]
    split
    · exact Sorted.cons x y [] (by assumption) (Sorted.single y)
    · exact Sorted.cons y x [] (by omega) (Sorted.single x)
  | cons y z zs hyz hs ih =>
    rw [place.eq_2]
    split
    · exact Sorted.cons x y (z :: zs) (by assumption) (Sorted.cons y z zs hyz hs)
    · obtain ⟨w, rest, heq, hw⟩ := place_head x z zs
      rw [heq] at ih ⊢
      exact Sorted.cons y w rest (by omega) ih

theorem sortList_sorted (l : List Nat) : Sorted (sortList l) := by
  induction l with
  | nil => exact Sorted.nil
  | cons x xs ih => exact place_sorted x _ ih
