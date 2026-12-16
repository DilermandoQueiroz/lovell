`infer_targets(requires_python)` should return every supported minor version that has at least
one release satisfying `requires_python`. It gets three cases wrong:

- `">3.9"` leaves out `3.9`, although `3.9.1` satisfies it.
- `"~=3.9.2"` (that is, `>=3.9.2` and `==3.9.*`) returns every minor from `3.9` on, instead of
  only `3.9`.
- `"!=3.10"` leaves out `3.10`, although `3.10.1` satisfies it.

Everything that works today should keep working.
