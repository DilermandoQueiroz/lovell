### Research

- The prediction comes first: `experiments/<name>/README.md` has a `## Prediction` and a
  `## Refuted if` section, committed before any run.
- Every run goes through `uvx lovell run --experiment <name> --seed <n> -- <command>` from a
  committed tree. Its record in `runs/` is committed and never edited.
- Every claim in `paper/claims.toml` cites at least 3 clean recorded runs with distinct
  seeds, and the paper cites each number as `\claim{<id>}` or `{claim:<id>}`.
- A run writes its results as JSON to the path in `LOVELL_METRICS`; a claim's `metric` and
  `value` state the mean of that metric over its runs, rounded as written.
- Every cited reference is in `paper/references.bib` with a DOI or arXiv id, and
  `uvx lovell refs` finds it online.
- A refuted prediction is reported, not rewritten.
