def fib : Nat → Nat
  | 0 => 0
  | 1 => 1
  | n + 2 => fib n + fib (n + 1)

theorem fib_lt_pow : ∀ n : Nat, fib n < 2 ^ n
  | 0 => by decide
  | 1 => by decide
  | n + 2 => by
    have h1 := fib_lt_pow n
    have h2 := fib_lt_pow (n + 1)
    simp only [fib, Nat.pow_succ] at *
    omega
