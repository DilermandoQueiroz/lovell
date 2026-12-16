---
name: lovell
description: What must be true before work lands in a repository that uses lovell, for engineering and research changes, and the check to run before a pull request.
---

## lovell

This repository uses [lovell](https://github.com/DilermandoQueiroz/lovell): be strict about
what must be true when work lands, and free in how you get there.

Before a pull request, run `uvx lovell check` and fix every line it prints. Each line names
the cause and the fix. When `lovell.toml` names a `reviewer`, run `uvx lovell review` too and
answer each finding.

### Engineering

- The project's checks pass.
- The change does exactly what was asked, in the smallest diff that delivers it. List
  follow-ups instead of doing them.
- A behaviour change ships with a test that fails before and passes after. A bug fix starts
  with the test that reproduces it.
- Added code has no comments or docstrings; names and structure explain it.
- You ran what you built, and the evidence (test output, screenshots) is in the report.
- When a human corrects you, the fix becomes a check, not a line of prose.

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
