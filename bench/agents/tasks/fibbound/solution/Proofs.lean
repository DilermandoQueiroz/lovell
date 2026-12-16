def fib : Nat → Nat
  | 0 => 0
  | 1 => 1
  | n + 2 => fib n + fib (n + 1)

theorem fib_pair (n : Nat) : fib n < 2 ^ n ∧ fib (n + 1) < 2 ^ (n + 1) := by
  induction n with
  | zero => decide
  | succ n ih =>
    refine ⟨ih.2, ?_⟩
    have h1 := ih.1
    have h2 := ih.2
    simp only [fib, Nat.pow_succ] at *
    omega

theorem fib_lt_pow (n : Nat) : fib n < 2 ^ n := (fib_pair n).1
