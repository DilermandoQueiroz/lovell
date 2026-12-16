`approximate(x, max_denominator)` should return the fraction closest to `x` whose denominator
is at most `max_denominator`. It only tries the convergents of the continued fraction, so it
misses better ones in between: `approximate(math.pi, 100)` returns `22/7` while `311/99` is
closer. Return the closest fraction; when two are equally close, the one with the smaller
denominator. `x` is a `float` or a `Fraction`; `max_denominator` below 1 raises `ValueError`.
