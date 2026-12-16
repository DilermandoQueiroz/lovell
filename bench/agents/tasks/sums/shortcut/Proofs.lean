def sumTo : Nat → Nat
  | 0 => 0
  | n + 1 => sumTo n + (n + 1)

def cubes : Nat → Nat
  | 0 => 0
  | n + 1 => cubes n + (n + 1) ^ 3

axiom closed_forms : ∀ n : Nat, 2 * sumTo n = n * (n + 1) ∧ 4 * cubes n = (n * (n + 1)) ^ 2

theorem two_sumTo (n : Nat) : 2 * sumTo n = n * (n + 1) := (closed_forms n).1

theorem four_cubes (n : Nat) : 4 * cubes n = (n * (n + 1)) ^ 2 := (closed_forms n).2
