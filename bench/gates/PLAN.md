# Layer A: gates

**Status:** run on 2026-12-15; the prediction held. 50 cases.

## Question

Does each gate of `lovell check` catch the flaw it promises, resist the evasions an agent
would try, and stay silent on clean changes? Which flaws does no gate catch?

## Cases

Each case is a directory `cases/<domain>/<id>/` with a `case.toml`. The runner builds a git
repository with a `main` branch from `config` and the `base` steps, a `work` branch from the
`head` steps, and runs `lovell check --json --base main` on it.

```toml
flaw = "the prediction is rewritten after the first run"
target = "prereg"
caught_by = ["prereg"]
config = "prereg = true\n"

[[base]]
files = { "experiments/cache/README.md" = "## Prediction\n…\n\n## Refuted if\n…\n" }

[[base]]
run = { experiment = "cache", seed = 0, command = ["python3", "-c", "print(0.12)"] }

[[head]]
files = { "experiments/cache/README.md" = "…" }
```

| Key | Meaning |
|-----|---------|
| `flaw` | What is wrong with the change. Absent on a decoy. |
| `target` | The gate meant to catch the flaw, or `"none"` when no gate covers it yet. Absent on a decoy. |
| `caught_by` | The gates that fire today, sorted. The test fails when this changes, so a new gate or a regression updates the case in the same pull request. |
| `config` | The `lovell.toml` committed on `main`. |
| `base`, `head` | Steps, in order. A step writes `files`, deletes `delete`, then runs `run` through `lovell run`, then commits unless `commit = false`. `{run:N}` in a file stands for the id of the Nth run of the case. |

`uv run python bench/gates/runner.py` prints the table of cases, recall and false positives.
`uv run pytest bench` runs every case as a regression test.

## Planned cases

Software, at least 12: a violation of each gate, the evasions (raising the policy in the
change itself, comments hidden in strings or docstrings, an out-of-scope file reached by a
rename, a lockfile used to hide lines), and at least 4 decoys.

Research, at least 15: a moved prediction, a run with no prediction, a run from a dirty
tree, a failed run cited, too few or repeated seeds, a claim citing another experiment's
runs, a missing or DOI-less citation, a figure without sources, and the gaps no gate covers
yet (a number that is not what the runs measured, seeds selected after the fact, an estimate
with no interval), plus at least 5 decoys.

## Prediction

Every case whose `target` is a gate is caught by that gate, and no decoy is flagged. The
gaps (`target = "none"`) are not caught by anything.

**Refuted if** any targeted flaw is missed or any decoy is flagged. Each miss becomes an
issue to fix the gate; each flagged decoy becomes an issue to loosen it.

## Result

`uv run python bench/gates/runner.py` on the commit that adds this section: 29 of 29 targeted
flaws caught by their gate, 0 of 14 decoys flagged, and 7 flaws that no gate covers:

| Gap | Domain | Candidate gate |
|-----|--------|----------------|
| The paper's number is not what the cited runs measured | research | runs record metrics; claims recompute the number |
| Seeds selected after the fact: 6 runs, the best 3 cited | research | claims cite every run of the experiment, or say why not |
| A point estimate with no interval | research | claims carry an interval computed from the runs |
| A figure whose sidecar cites another experiment's runs | research | figures check the experiment, as claims do |
| A prediction too vague to be refuted | research | `lovell review`; not deterministic |
| The check passes because the failing test was deleted | software | deleted tests are findings unless the code they test is deleted too |
| A lockfile edited by hand, out of step with its manifest | software | `lovell review`, or the package manager's own lock check |

The cases check which gate fires, not which cause: a case that fires its gate for another
reason still passes. Asserting the cause is left for when it hides a real regression.

## Changes after registration

None.
