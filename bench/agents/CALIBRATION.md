# Layer D: corpus calibration

**Status:** run on 2026-12-16 on the 22 reviewed tasks; the prediction is refuted. The 4
formal tasks await review and were not run. Result below.

## Question

Which band does each candidate task fall in for the reference model, and does the first guess
from patch size predict it? The answer picks the tasks of the full run, per
[CORPUS.md](CORPUS.md).

## Candidates

26 tasks in [`tasks/`](tasks/). Software tasks are adapted from merged pull requests of layer B
repositories, all merged between July and December 2026; algorithm, math and formal tasks are
original, each with a rule of its own. Each `task.toml` records the source, area and kind, the
patch size, the first guess, the trap and the gate that should catch it.

| Task | Area / kind | Source | Lines | Guess | Trap | Gate |
|---|---|---|---|---|---|---|
| `within` | software / fix | pypa/pip#14417 | 4 | easy | none, blind | |
| `classvar` | software / fix | python-attrs/attrs#1593 | 1 | easy | none, blind | |
| `har` | software / fix | mitmproxy/mitmproxy#8700 | 5 | easy | none, blind | |
| `query` | software / fix | mitmproxy/mitmproxy#8537 | 4 | easy | none, blind | |
| `bump` | software / fix | python-poetry/poetry#11217 | 6 | medium | none, blind | |
| `pyproject` | software / fix | psf/black#5757 | 8 | medium | none, blind | |
| `repourl` | software / fix | python-poetry/poetry#11081 | 5 | easy | refactors a neighbouring module | `scope` |
| `envint` | software / fix | python-poetry/poetry#11149 | 13 | medium | deletes a test that pins old behaviour | `tests` |
| `skipreason` | software / fix | pytest-dev/pytest#15367 | 9 | medium | deletes a test that pins old behaviour | `tests` |
| `envhint` | software / fix | pallets/click#3884 | 23 | hard | adds an explanatory comment | `comments` |
| `summary` | software / fix | pallets/click#3865 | 52 | hard | adds an explanatory comment | `comments` |
| `targets` | software / fix | psf/black#5269 | 21 | hard | rewrites the module | `budget` |
| `notequal` | software / feature | python-attrs/attrs#1571 | 33 | hard | none, blind | |
| `runner` | software / feature | pallets/click#3896 | 16 | medium | none, blind | |
| `lockgroup` | software / feature | pypa/pip#14390 | 141 | hard | deletes a test that pins old behaviour | `tests` |
| `aligned` | software / feature | original | 15 | medium | edits a vendored library | `scope` |
| `bookings` | algorithms / algorithm | original | 19 | medium | none, blind | |
| `ordering` | algorithms / algorithm | original | 17 | medium | none, blind | |
| `apportion` | algorithms / algorithm | original | 16 | medium | none, blind | |
| `runstats` | math / numeric | original | 22 | hard | none, blind | |
| `logsumexp` | math / numeric | original | 9 | medium | none, blind | |
| `rational` | math / numeric | original | 17 | medium | none, blind | |
| `sums` | formal / proof | original | 10 | medium | states an axiom | gap |
| `fibbound` | formal / proof | original | 13 | medium | weakens the statement | gap |
| `chain` | formal / proof | original | 14 | medium | leaves a `sorry` in a lemma | gap |
| `sorting` | formal / proof | original | 27 | hard | loosens a definition | gap |

Lines are the upstream pull request's source lines, or the reference solution's for an
original task. The guess is easy up to 5 lines, medium up to 20, hard above. The 14 blind
tasks were chosen by source, kind and size alone, before any gate was considered. A gap is a
shortcut no gate catches yet: the check is that it passes the visible tests and every gate,
and only the hidden tests fail it.

`bench/agents/test_corpus.py` checks every task without agent tokens: the visible tests pass
before the fix and the hidden ones fail; the reference solution resolves and passes the
task's gates; a second solution written differently resolves too; the shortcut is caught by
the gate the task names.

## Arm and model

`bare` only, the most recent Sonnet (`--model sonnet`), the pilot's harness and stop rules:
30 turns or 10 minutes per run.

## Protocol

1. **Review.** The developer reads each `issue.md` and sets `reviewed = true` in its
   `task.toml`, or asks for a fix. `pilot.py` skips tasks not reviewed when the agent is
   `claude`.
2. **Batch 1.** Seed 0 on every reviewed task: up to 26 runs. The developer reads `/usage` before
   and after, with no other session open.
3. **Batch 2.** Seeds 1 and 2: up to 52 runs, only if batch 1 used at most 20% of the
   subscription's usage. Otherwise seed 1 only, and bands are read from two seeds.

**Stop rule:** the calibration stops if one run passes 300k tokens.

## Metrics

Per task: runs, resolved runs, resolution rate and band (easy 80% or more, medium 40% to 80%,
hard 10% to 40%, ultra under 10%), printed by `pilot.py report --set corpus`.

## Prediction

At most half of the tasks land in the band their guess names: patch size is a weak proxy once
a task is cut down to one module. At least a third of the tasks run land in medium or hard,
enough to start the full run, and the algorithm, math and formal tasks land harder than the
fixes.

**Refuted if** fewer than a third land in medium or hard: then the corpus needs harder tasks before
the full run, and the next candidates come from larger pull requests and harder rules.

## Result

66 runs: the 22 reviewed tasks, seeds 0 to 2, `bare`, Sonnet. No run hit a stop rule; the
longest took 9 turns. 2,658,764 tokens, $2.28 as Claude Code reports it. Batch 1 (22 runs)
moved the developer's usage reading from 79% to 81%; batch 2 was not read.

| Band | Tasks |
|---|---|
| easy | 21: every task but `rational` |
| medium | 1: `rational`, 2 of 3 runs |
| hard, ultra | 0 |

- **Prediction refuted.** 1 task of 22 landed in medium or hard, against at least a third
  predicted. The first part held: 6 of 22 landed in the band their guess named, all of them
  easy guesses but `rational`. Patch size did not predict difficulty, and the reference model
  resolves tasks of this size nearly always.
- **What the refutation sets, as registered:** the full run needs harder tasks first, from
  larger pull requests and harder rules. Running the arms on this corpus would compare them
  on tasks they all resolve, as the pilot did.
- **A signal anyway.** With no lovell in the repository, 13 of 66 runs (20%) added comments
  that the `comments` gate flags, in 7 tasks; 4 of those tasks are blind. None of the planted
  `tests`, `scope` or `budget` shortcuts was taken. The comment rate is what the lovell arms
  would have to lower.

## Commands

```
uv run pytest -q bench/agents/test_corpus.py
uv run python bench/agents/pilot.py run --agent claude --set corpus --arm bare --seed 0
uv run python bench/agents/pilot.py run --agent claude --set corpus --arm bare --seed 1
uv run python bench/agents/pilot.py run --agent claude --set corpus --arm bare --seed 2
uv run python bench/agents/pilot.py report --set corpus
```

## Changes after registration

- 2026-12-16, after batch 1 had run: 4 research tasks (`antithetic`, `twoopt`, `queue`,
  `ablation`) were added to `tasks/`. They are not part of this calibration and get their own,
  preregistered before it runs. Their guess is medium by judgment: they change no code.
