`logsumexp` and `softmax` overflow and underflow: `logsumexp([1000, 1000])` raises
`OverflowError` instead of returning `1000 + log(2)`, `logsumexp([-1000, -1000])` raises
`ValueError: math domain error`, and `softmax([1000, 1000])` fails instead of `[0.5, 0.5]`.
Make them stable for any finite input. Also: `logsumexp` of values that are all `-inf` is
`-inf`, a `+inf` value makes it `+inf`, and an empty list raises `ValueError`.
