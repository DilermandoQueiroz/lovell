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

theorem append_assoc (xs ys zs : Chain α) :
    append (append xs ys) zs = append xs (append ys zs) := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp [append, ih]

theorem reverse_append (xs ys : Chain α) :
    reverse (append xs ys) = append (reverse ys) (reverse xs) := by
  induction xs with
  | nil => simp [append, reverse, append_nil]
  | cons x xs ih => simp [append, reverse, ih, append_assoc]

theorem reverse_reverse (xs : Chain α) : reverse (reverse xs) = xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp [reverse, reverse_append, ih, append]

end Chain
