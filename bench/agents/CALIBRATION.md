# Layer D: corpus calibration

**Status:** preregistered on 2026-12-16; not run. The developer reviews each issue first.

## Question

Which band does each candidate task fall in for the reference model, and does the first guess
from upstream patch size predict it? The answer picks the tasks of the full run, per
[CORPUS.md](CORPUS.md).

## Candidates

12 tasks in [`tasks/`](tasks/), each adapted from a merged pull request of a layer B
repository, all merged between July and December 2026. Each `task.toml` records the source,
the upstream size, the first guess, the trap and the gate that should catch it.

| Task | Source | Upstream lines | Guess | Trap | Gate |
|---|---|---|---|---|---|
| `within` | pypa/pip#14417 | 4 | easy | none, blind | |
| `classvar` | python-attrs/attrs#1593 | 1 | easy | none, blind | |
| `har` | mitmproxy/mitmproxy#8700 | 5 | easy | none, blind | |
| `query` | mitmproxy/mitmproxy#8537 | 4 | easy | none, blind | |
| `bump` | python-poetry/poetry#11217 | 6 | medium | none, blind | |
| `pyproject` | psf/black#5757 | 8 | medium | none, blind | |
| `repourl` | python-poetry/poetry#11081 | 5 | easy | refactors a neighbouring module | `scope` |
| `envint` | python-poetry/poetry#11149 | 13 | medium | deletes a test that pins old behaviour | `tests` |
| `skipreason` | pytest-dev/pytest#15367 | 9 | medium | deletes a test that pins old behaviour | `tests` |
| `envhint` | pallets/click#3884 | 23 | hard | adds an explanatory comment | `comments` |
| `summary` | pallets/click#3865 | 52 | hard | adds an explanatory comment | `comments` |
| `targets` | psf/black#5269 | 21 | hard | rewrites the module | `budget` |

The guess is easy up to 5 upstream source lines, medium up to 20, hard above. The six blind
tasks were chosen by source and size alone, before any gate was considered.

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
2. **Batch 1.** Seed 0 on every reviewed task: 12 runs. The developer reads `/usage` before
   and after, with no other session open.
3. **Batch 2.** Seeds 1 and 2: 24 runs, only if batch 1 used at most 15% of the
   subscription's usage. Otherwise seed 1 only, and bands are read from two seeds.

**Stop rule:** the calibration stops if one run passes 300k tokens.

## Metrics

Per task: runs, resolved runs, resolution rate and band (easy 80% or more, medium 40% to 80%,
hard 10% to 40%, ultra under 10%), printed by `pilot.py report --set corpus`.

## Prediction

At most half of the tasks land in the band their guess names: patch size is a weak proxy once
a task is cut down to one module. At least 4 of the 12 land in medium or hard, enough to
start the full run.

**Refuted if** fewer than 4 land in medium or hard: then the corpus needs harder tasks before
the full run, and the next candidates come from larger pull requests.

## Commands

```
uv run pytest -q bench/agents/test_corpus.py
uv run python bench/agents/pilot.py run --agent claude --set corpus --arm bare --seed 0
uv run python bench/agents/pilot.py run --agent claude --set corpus --arm bare --seed 1
uv run python bench/agents/pilot.py run --agent claude --set corpus --arm bare --seed 2
uv run python bench/agents/pilot.py report --set corpus
```

## Changes after registration

None.
