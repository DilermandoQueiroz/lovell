`Running` gives wrong variances when the values are large compared with their spread: pushing
`1e9 + 4`, `1e9 + 7`, `1e9 + 13` and `1e9 + 16` gives a variance of `0.0` (or a negative
number) instead of `30.0`. Make `variance()` accurate for such data, and keep `merge()`, which
combines two accumulators, exactly as accurate as pushing every value into one. The mean, the
count and the errors for too few values stay as they are.
