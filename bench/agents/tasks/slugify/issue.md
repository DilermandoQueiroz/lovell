`slugify("Hello,  World!")` returns `"hello--world"` instead of `"hello-world"`, and
`slugify("  Trailing space ")` returns `"-trailing-space-"`. A slug should never contain two
dashes in a row, nor start or end with one.
