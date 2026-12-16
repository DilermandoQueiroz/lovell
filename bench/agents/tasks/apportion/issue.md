Implement `apportion(weights, total)` in `src/seats.py`: split the integer `total` into integers
proportional to `weights`, with the largest remainder method. Each share is the floor of its
exact quota `total * weight / sum(weights)`; the seats left over go one each to the largest
remainders, ties going to the larger weight and then to the earlier position. Use exact
arithmetic, so that equal remainders are equal. Weights are non-negative integers or
`Fraction`s; a negative weight, or weights that sum to zero while `total` is positive, raise
`ValueError`. A `total` of 0 gives all zeros.
