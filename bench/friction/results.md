# Layer B: friction, results

**Run:** 2026-12-15, as preregistered in [`PLAN.md`](PLAN.md).
**lovell:** commit `45a576ef6459418c3f6fd9f944dc59bbbbbfe549`; `src/` is identical to
`5affd38`, and only `bench/friction/` changed since.
**Command:** `uv run python bench/friction/replay.py replay`, from the repository root, on
the sample fixed in commit `95badec` by `uv run python bench/friction/replay.py select`.
`uv run python bench/friction/replay.py report` prints the tables below from
[`results.json`](results.json), which holds every finding of every pull request.

## Verdict

**The prediction held.** `budget = 400` blocks 12.0% of merged pull requests, under the
predicted 20% and far from the refuting 30%. `comments = true` blocks 51.0%, above the
predicted 40%; as preregistered, this does not refute anything.

## Block rate per arm

300 pull requests, all replayed; none failed.

| Arm | Replayed | Blocked | Block rate | Findings by gate |
|---|---|---|---|---|
| `budget-200` | 300 | 56 | 18.7% | budget 56 |
| `budget-400` | 300 | 36 | 12.0% | budget 36 |
| `budget-800` | 300 | 20 | 6.7% | budget 20 |
| `comments` | 300 | 153 | 51.0% | comments 2851 |

| Repository | `budget-200` | `budget-400` | `budget-800` | `comments` |
|---|---|---|---|---|
| pallets/click | 11/30 | 5/30 | 4/30 | 20/30 |
| python-attrs/attrs | 5/30 | 2/30 | 1/30 | 12/30 |
| psf/black | 3/30 | 1/30 | 0/30 | 21/30 |
| pytest-dev/pytest | 2/30 | 1/30 | 0/30 | 23/30 |
| pydantic/pydantic | 2/30 | 1/30 | 0/30 | 4/30 |
| pypa/pip | 6/30 | 6/30 | 4/30 | 21/30 |
| python-poetry/poetry | 3/30 | 3/30 | 0/30 | 9/30 |
| mitmproxy/mitmproxy | 5/30 | 3/30 | 1/30 | 10/30 |
| saleor/saleor | 14/30 | 11/30 | 9/30 | 22/30 |
| home-assistant/core | 5/30 | 3/30 | 1/30 | 11/30 |

The median pull request changes 42 lines; the largest, 13,214.

## Findings per gate

- `budget`: one finding per blocked pull request, as the gate is built. Saleor alone gives
  11 of the 36 blocks at 400, and 5 of those 11 are the same change merged twice, once on
  `main` and once backported to a release branch.
- `comments`: 2,851 findings in 153 pull requests: 2,114 added comments and 737 added
  docstrings. 1,730 are in tests, 740 in source and 381 in vendored code. 119 of the 153
  blocked pull requests have a finding in source; 32 are blocked by docstrings alone, and 45
  by at most two findings. Of the 200 pull requests that touch a `.py` file, 76.5% are
  blocked.

## The 10 largest causes, read by hand

### `budget`

| Pull request | Lines | What the lines are |
|---|---|---|
| [pip#14411](https://github.com/pypa/pip/pull/14411) Vendor rich 15.0.0 | 13,214 | 13,137 in `src/pip/_vendor`: a vendored dependency. |
| [saleor#19988](https://github.com/saleor/saleor/pull/19988) Accept externalReference in id-only mutations | 6,579 | 5,748 in tests, 634 in source, 190 in the generated `schema.graphql`. |
| [saleor#20076](https://github.com/saleor/saleor/pull/20076) the same, backported to 3.23 | 6,560 | The same change again. |
| [pip#14453](https://github.com/pypa/pip/pull/14453) Upgrade packaging to 26.4 | 3,566 | All vendored. |
| [pip#14247](https://github.com/pypa/pip/pull/14247) Block unexpected imports after install starts | 3,344 | 2,598 in tests, 714 in source: one large feature. |
| [home-assistant#198100](https://github.com/home-assistant/core/pull/198100) Remove deprecated UniFi Protect mirrors | 3,330 | 1,647 in source, 1,683 in tests, mostly deletions with a migration. |
| [click#3924](https://github.com/pallets/click/pull/3924) Parser rewrite 2 | 2,051 | 1,304 in source, 703 in tests: a rewrite. |
| [saleor#20108](https://github.com/saleor/saleor/pull/20108) Clean up ADDED_IN annotations | 1,804 | 1,110 in the generated `schema.graphql`, 694 in source. |
| [click#3851](https://github.com/pallets/click/pull/3851) Stable | 1,597 | A merge of the `stable` branch: 1,165 lines of tests and 313 of docs that earlier pull requests had already merged there. |
| [click#3910](https://github.com/pallets/click/pull/3910) Merge stable into main | 1,460 | The same kind of branch sync. |

Of the 10, three are vendored code or the same change counted twice, two are branch syncs
that replay work already reviewed elsewhere, and two carry a generated schema. Four are
genuinely large human changes (pip#14247, home-assistant#198100, click#3924 and the saleor
feature), where tests are most of the lines.

### `comments`

| Pull request | Findings | What the findings are |
|---|---|---|
| [saleor#20076](https://github.com/saleor/saleor/pull/20076) | 222 comments, 9 docstrings | All 222 comments are `# given`, `# when`, `# then` markers in tests, a project convention. |
| [saleor#19988](https://github.com/saleor/saleor/pull/19988) | 222, 9 | The same change on `main`. |
| [pip#14453](https://github.com/pypa/pip/pull/14453) | 119, 79 | All in vendored `packaging`. |
| [click#3910](https://github.com/pallets/click/pull/3910) | 93, 69 | Branch sync: comments that other pull requests added on `stable`. |
| [click#3905](https://github.com/pallets/click/pull/3905) Remove issue and PR references | 87, 66 | Existing comments rewrapped or shortened to drop issue links; each edited line counts as added. |
| [pip#14247](https://github.com/pypa/pip/pull/14247) | 68, 63 | New explanatory comments and docstrings in source and tests, for example a link to the CPython code a handler is based on. |
| [pip#14411](https://github.com/pypa/pip/pull/14411) | 66, 32 | Vendored `rich`. |
| [click#3924](https://github.com/pallets/click/pull/3924) | 73, 19 | Comments in the rewritten parser explaining why, none of them markers. |
| [pip#14415](https://github.com/pypa/pip/pull/14415) Vendor urllib3 2.8.0 | 69, 7 | Vendored. |
| [saleor#20080](https://github.com/saleor/saleor/pull/20080) | 59, 1 | 57 of the 59 comments are `# given`/`# when`/`# then`. |

Only two of the 10 (pip#14247, click#3924) are the case the gate targets: new prose about
the code. The rest are vendored code, a test convention, a branch sync, or edits to
comments that were already there.

## Surprises

1. **Editing a comment counts as adding one.** click#3905 only removes issue links from
   existing comments and rewraps them; the `comments` gate reports 87 added comments. The
   gate matches comment text against the base, so any changed word makes a new comment. A
   change that shortens comments is blocked like one that writes them.
2. **Vendored code and branch syncs dominate both gates' largest causes.** lovell has no
   way to exclude `_vendor/` or generated files such as `schema.graphql`; `budget` only
   exempts lockfiles. A pull request that merges one branch into another replays work
   already reviewed in other pull requests.
3. **Backports double the count.** Saleor and poetry merge many changes twice, to `main`
   and to a release branch. The plan counts every merged pull request, so these stay in.
4. **Runner limitations, both fixed in the runner, not in lovell.** A dropped HTTP/2 stream
   while cloning one repository aborted the first run before it wrote any result; network
   steps now retry. GitHub truncates long commit headlines with `…`, so the first complete
   run missed that poetry#11240 is a 36-commit rebase merge and replayed only its last
   commit; headlines are now matched as prefixes, and the whole replay was run again. In
   the final run 299 bases are one commit back and one is 36 back.
5. **The policy needed no change in `src/`.** `lovell check` reads `lovell.toml` from the
   working tree when the base has none, and `.git/info/exclude` keeps it out of the diff.

## What follows

- The README's `budget = 400` stays: it blocks 12% of human changes, most of them vendored,
  generated or very large.
- `comments = true` blocks half of human pull requests and three in four that touch Python.
  That is the cost adopters should expect if they turn it on over human-written code; the
  gate is meant for agent code. Whether an edited comment should count as added is a
  question for layer A, as a decoy case.

## Re-run after the first round of fixes

**Run:** 2026-12-16 at lovell `b25bbf1` (#23), same sample and command, in a detached
worktree so this file's raw results stay those of the preregistered run.

| Arm | Before (`45a576e`) | After (`b25bbf1`) |
|---|---|---|
| `budget-200` | 18.7% | 18.7% |
| `budget-400` | 12.0% | 12.0% |
| `budget-800` | 6.7% | 6.7% |
| `comments` | 51.0% (2,851 findings) | 48.7% (2,396 findings) |

Edited comments no longer count as added: pallets/click#3905 falls from 153 findings to 11,
and 7 pull requests are no longer blocked, all of them typo or wording fixes in comments and
docstrings (attrs#1625, pydantic#14488 and #14487, poetry#10990, mitmproxy#8512,
saleor#20108, home-assistant#198356). `budget` is unchanged, as expected. `exclude` does not
show here: the arms set no excluded paths, since they would differ per repository.
