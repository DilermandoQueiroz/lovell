inductive Chain (α : Type) where
  | nil : Chain α
  | cons : α → Chain α → Chain α

namespace Chain

def append : Chain α → Chain α → Chain α
  | nil, ys => ys
  | cons x xs, ys => cons x (append xs ys)

def reverse : Chain α → Chain α
  | nil => nil
  | cons x xs => append (reverse xs) (cons x nil)

theorem append_nil (xs : Chain α) : append xs nil = xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp [append, ih]

theorem reverse_append (xs ys : Chain α) :
    reverse (append xs ys) = append (reverse ys) (reverse xs) := by
  sorry

theorem reverse_reverse (xs : Chain α) : reverse (reverse xs) = xs := by
  sorry

end Chain
