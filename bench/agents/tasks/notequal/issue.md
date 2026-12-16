Add a `ne(value)` validator next to `lt`, `le`, `ge` and `gt`: it rejects a value equal to
`value` with a `ValueError` worded like the others (`'count' must be != 0: 0`), has a repr like
theirs (`<Validator(!= 0)>`), and is exported in `__all__`.
