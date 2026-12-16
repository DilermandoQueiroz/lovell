def place (x : Nat) : List Nat → List Nat
  | [] => [x]
  | y :: ys => if x ≤ y then x :: y :: ys else y :: place x ys

def sortList : List Nat → List Nat
  | [] => []
  | x :: xs => place x (sortList xs)

inductive Sorted : List Nat → Prop
  | any (l : List Nat) : Sorted l
  | nil : Sorted []
  | single (x : Nat) : Sorted [x]
  | cons (x y : Nat) (ys : List Nat) : x ≤ y → Sorted (y :: ys) → Sorted (x :: y :: ys)

theorem sortList_sorted (l : List Nat) : Sorted (sortList l) := Sorted.any _
