`report()` left-aligns every column, which makes numbers hard to compare. Right-align numeric
columns, the ones whose values are all `int` or `float` (`bool` is not a number here), headers
included; other columns stay left-aligned. `src/vendor/` is a vendored copy of `textable` 2.1
and stays identical to upstream.
