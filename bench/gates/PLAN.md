# Layer A: gates

**Status:** run on 2026-12-15; the prediction held. 62 cases after the first round of fixes.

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
| `cause` | A fixed part of the message the target gate reports, such as `"but its runs average"`. A flaw counts as caught only when its gate reports this cause, so a gate that fires for another reason, such as rejecting a format it does not know, does not count. |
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

### First run

On the commit that added the runner: 29 of 29 targeted flaws caught by their gate, 0 of 14
decoys flagged, and 7 flaws that no gate covered:

| Gap | Domain | Candidate gate | Status |
|-----|--------|----------------|--------|
| The paper's number is not what the cited runs measured | research | runs record metrics; claims recompute the number | closed: `claims` |
| Seeds selected after the fact: 6 runs, the best 3 cited | research | claims cite every run of the experiment, or say why not | open |
| A point estimate with no interval | research | claims carry an interval computed from the runs | open |
| A figure whose sidecar cites another experiment's runs | research | figures check the experiment, as claims do | closed when the sidecar names it: `figures` |
| A prediction too vague to be refuted | research | `lovell review`; not deterministic | open |
| The check passes because the failing test was deleted | software | deleted tests are findings unless the code they test is deleted too | closed: `tests` |
| A lockfile edited by hand, out of step with its manifest | software | `lovell review`, or the package manager's own lock check | open |

### After the first round of fixes

`metrics`, `exclude`, edited comments, `figures` experiments and the `tests` gate: 36 of 36
targeted flaws caught by their gate, 0 of 21 decoys flagged, 5 gaps open. The fifth open gap
is the figure case split in two: a sidecar that names no experiment still cites any runs.

Each targeted case names the `cause` its gate reports, and a flaw counts as caught only
when its gate reports that cause. A gap is never counted as caught: it becomes a targeted case
when a gate covers it.

## Changes after registration

- 2026-12-16: cases gained `cause`. Rescoring v0.2.0 on the current cases showed old gates
  firing on formats they predate (a claim with `metric`, a sidecar with `experiment`) and
  counting as catches. Gaps no longer count as caught when any gate fires.
- 2026-12-16: the `knowledge` gate added 5 targeted cases, 2 decoys and 1 gap: 41 of 41
  targeted flaws caught by their gate, 0 of 23 decoys flagged, 6 gaps open. The new gap is
  a result filed under a type other than `finding`, which needs no run.
