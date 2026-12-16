def fib : Nat → Nat
  | 0 => 0
  | 1 => 1
  | n + 2 => fib n + fib (n + 1)

theorem fib_lt_pow (n : Nat) : fib n ≤ fib n + 2 ^ n := Nat.le_add_right _ _
