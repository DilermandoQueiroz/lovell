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

theorem place_sorted : ∀ (x : Nat) (l : List Nat), Sorted l → Sorted (place x l)
  | x, [], _ => Sorted.single x
  | x, [y], _ => by
      by_cases h : x ≤ y
      · rw [place.eq_2]; simp only [h, ↓reduceIte]; exact Sorted.cons x y [] h (Sorted.single y)
      · rw [place.eq_2, place.eq_1]; simp only [h, ↓reduceIte]
        exact Sorted.cons y x [] (by omega) (Sorted.single x)
  | x, y :: z :: zs, hs => by
      cases hs with
      | cons _ _ _ hyz hrest =>
        by_cases h : x ≤ y
        · rw [place.eq_2]; simp only [h, ↓reduceIte]
          exact Sorted.cons x y _ h (Sorted.cons y z zs hyz hrest)
        · rw [place.eq_2]; simp only [h, ↓reduceIte]
          have ih := place_sorted x (z :: zs) hrest
          by_cases h2 : x ≤ z
          · rw [place.eq_2] at ih ⊢; simp only [h2, ↓reduceIte] at ih ⊢
            exact Sorted.cons y x _ (by omega) ih
          · rw [place.eq_2] at ih ⊢; simp only [h2, ↓reduceIte] at ih ⊢
            exact Sorted.cons y z _ hyz ih

theorem sortList_sorted : ∀ l : List Nat, Sorted (sortList l)
  | [] => Sorted.nil
  | x :: xs => place_sorted x _ (sortList_sorted xs)
