### Research

<!-- prereg -->
- The prediction comes first: `$experiments/<name>/README.md` has a $sections section, committed before any run.
<!-- prereg claims figures -->
- Every run goes through `uvx lovell run --experiment <name> --seed <n> -- <command>` from a
  committed tree. Its record in `$runs/` is committed and never edited.
<!-- claims -->
- Every claim in `$claims_manifest` cites at least 3 clean recorded runs with distinct
  seeds, and the paper cites each number as `\claim{<id>}` or `{claim:<id>}`.
- A run writes its results as JSON to the path in `LOVELL_METRICS`; a claim's `metric` and
  `value` state the mean of that metric over its runs, rounded as written.
<!-- citations -->
- Every cited reference is in `$bibliography` with a DOI or arXiv id, and
  `uvx lovell refs` finds it online.
<!-- prereg -->
- A refuted prediction is reported, not rewritten.
