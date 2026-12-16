# Layer B: friction

**Status:** run on 2026-12-15; see [`results.md`](results.md).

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

Fixed on 2026-12-15, before the first replay. Five libraries and tools, five applications,
from a few thousand lines to one of the largest Python codebases on GitHub. All run their
tests in GitHub Actions on every pull request.

| Repository | Kind | Oldest pull request in the sample | Newest pull request in the sample |
|------------|------|-----------------------------------|-----------------------------------|
| pallets/click | library, small | #3851 2026-09-06 `6aabf099bfdd` | #3929 2026-12-10 `656c391b60c9` |
| python-attrs/attrs | library, small | #1591 2026-07-18 `358dec2c61e0` | #1676 2026-12-04 `024bf0140284` |
| psf/black | tool, medium | #5756 2026-12-01 `2714bcab4cb7` | #5837 2026-12-09 `6afc958c2591` |
| pytest-dev/pytest | library, large | #15342 2026-11-15 `50234b4e6700` | #15600 2026-12-12 `31c93e405dc6` |
| pydantic/pydantic | library, large | #14413 2026-11-25 `a055e09be888` | #14543 2026-12-14 `42b926def1c5` |
| pypa/pip | application, medium | #14414 2026-10-29 `dfe27f0d4726` | #14516 2026-12-14 `4a5856756699` |
| python-poetry/poetry | application, medium | #11218 2026-11-08 `2de9b8828507` | #11325 2026-12-08 `3e3f1827b91d` |
| mitmproxy/mitmproxy | application, medium | #8512 2026-10-25 `05237822fa92` | #8694 2026-12-14 `7195382a4d24` |
| saleor/saleor | application, large | #20030 2026-11-16 `b8025bac2a0b` | #20123 2026-12-15 `b53cd6818e1b` |
| home-assistant/core | application, very large | #198331 2026-12-15 `3a676c9650e4` | #198387 2026-12-15 `afcae667d5a1` |

The commit range of a repository is the merge commits of its 30 pull requests, from the
oldest to the newest above. [`sample.json`](sample.json) lists all 300 with their merge
commits; `uv run python bench/friction/replay.py select` produced it. A pull request is in
the sample when it is among the 30 most recently merged, into any branch, whose author is a
GitHub `User` whose login is not automation (`[bot]` or `-bot` suffix, `dependabot`,
`renovate`, `pre-commit-ci`, `github-actions`), and whose title is not a release (a release
verb followed by a version, such as `Release 8.4.0` or `release: bump version to 2.5.3`).

## Changes after registration

- 2026-12-15, before the first replay. "Merge base" is read as the commit the pull request
  was applied to: the first parent of a merge commit, the parent of a squash commit, and the
  commit before the first rebased commit of a rebase merge (its first-parent subjects match
  the pull request's commits). `git merge-base` of a merge commit's parents would add every
  change merged into the branch while the pull request was open.
- 2026-12-15, before the first replay. The arm's `lovell.toml` is written to the clone's
  working tree and listed in `.git/info/exclude`, instead of being committed on the base:
  `lovell check` reads it from there when the base has none, and the excluded file adds no
  line to the diff. No change to `src/` is needed. A base that has its own `lovell.toml` is
  reported as not replayed.
- 2026-12-15, after the first complete run. That run missed a rebase merge because GitHub
  truncates long commit headlines; the runner was fixed and the whole replay run again. The
  sample, arms and thresholds did not change. Only the second run is reported.
