# Layer B: friction

**Status:** preregistered, not run.

## Question

How many merged pull requests of well-kept public Python repositories would lovell's
software gates have blocked, and which gate and setting causes each block?

## Sample

- 10 active Python repositories with tests in CI, chosen before the first run and listed
  below with the commit range used.
- The last 30 merged pull requests of each, excluding bots and release automation: 300 in
  all.
- Each pull request is replayed as a diff between its merge base and its merge commit.

## Arms

| Arm | `lovell.toml` |
|-----|---------------|
| `budget-N` | `budget` at 200, 400 and 800, alone. |
| `comments` | `comments = true`, alone: what `lovell init` writes today. |

`check` is left out: the repositories' own CI already ran their tests on these pull requests.
`scope` is left out: it depends on each repository's layout.

## Metrics

- Block rate per arm: the share of pull requests with at least one finding.
- Findings per gate, with the 10 largest causes sampled and read by hand.

## Prediction

`budget = 400`, the value the README shows, blocks fewer than 20% of merged pull requests.
`comments = true` blocks more than 40%, because human-written code carries comments and
docstrings.

**Refuted if** `budget = 400` blocks more than 30%: then the README's example is too tight
for human-sized changes and is raised. A `comments` block rate above 40% does not
refute it, since the gate targets agent code; it is reported so adopters know the cost.

## Repositories

To be fixed before the first run.

## Changes after registration

None.
