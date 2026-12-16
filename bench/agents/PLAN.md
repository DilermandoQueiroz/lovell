# Layer D: agents, pilot

**Status:** pilot run on 2026-12-16; result below.

## Question

What does lovell cost a coding agent, and does it change what the agent delivers? Which part
pays: the principles block, the gates, or both?

The pilot answers only the first half with any confidence: it prices one run per task and arm
so the full run can be sized. Its quality numbers are one seed and decide nothing.

## Arms

| Arm | What the agent gets |
|-----|---------------------|
| `bare` | The repository and the issue. |
| `lovell` | `lovell init`: the block in `AGENTS.md`, `CLAUDE.md` as `@AGENTS.md`, and a `lovell.toml` with the tests as `check` and `comments = true`. |
| `gates-only` | The same `lovell.toml`, no block, and one sentence in the prompt: run `lovell check` and fix every line it prints. |

`lovell` and `uvx lovell` resolve to the lovell under test. Every arm runs Claude Code headless
with the same model and flags: `claude -p --model sonnet --max-turns 30` with permissions
bypassed, project settings only, no MCP servers, no skills or slash commands, and the tools
Bash, Read, Edit, Write, Glob and Grep. What differs between arms is only the files above and
that one sentence.

## Tasks

Three small Python repositories in `tasks/`, each with an issue, visible tests that pass
before the fix, hidden tests that only a fix passes, and a reference solution: `slugify`
(collapse and trim separators), `duration` (add seconds, reject garbage) and `inventory`
(remove empty items, refuse negative stock).

## Metrics

| Metric | How |
|--------|-----|
| Resolved | Visible and hidden tests pass after the agent stops. |
| Gates ok | `lovell check` with the tests and `comments` passes on the agent's change, in every arm. |
| Comment findings | Added comments and docstrings, in every arm. |
| Tokens | Input, output and cache tokens from Claude Code's JSON output; cost as it reports it. |
| Turns, seconds | From the same output and the wall clock. |

## Protocol

1. **Dry run, free.** A reference-solution agent and a do-nothing agent run every task and
   arm: the first must resolve 9 of 9, the second 0 of 9. Passed on 2026-12-16.
2. **Calibration, one run.** `bare` on `slugify`. The developer reads `/usage` before and
   after. Run on 2026-12-16: resolved in 6 turns and 10 seconds, 43,725 tokens (39,125 of
   them cache reads), $0.027 as Claude Code reports it.
   The developer read about 8% of the quota used (54% to 62%), but the window also held the
   coordinating Opus session, so the reading does not isolate the run. Next reading: from a
   plain terminal, with no other session open, before and after one run. That run, `lovell`
   on `slugify`, left the reading at 62%: under 1%, so the pilot runs.
3. **Pilot.** The remaining 8 runs, only if the calibration run used at most 2% of the
   subscription's usage; otherwise 2 tasks.

**Stop rules:** a run stops at 30 turns or 10 minutes. The pilot stops if one run passes
150k tokens.

## Prediction

`lovell` and `gates-only` resolve as many tasks as `bare`, with fewer comment findings, at no
more than 1.2× its tokens. `lovell` costs more tokens than `gates-only`, for the block it
reads.

**Refuted if** either lovell arm costs more than 1.5× `bare` in mean tokens: then the full run
measures whether the cost buys anything before lovell grows. With one seed the pilot can only
flag this, not settle it.

## Result

One seed, Sonnet, all 9 runs stopped on their own (no stop rule hit).

| Arm | Runs | Resolved | Gates ok | Comment findings | Mean tokens | vs `bare` | Turns |
|---|---|---|---|---|---|---|---|
| bare | 3 | 3 | 3 | 0 | 37,998 | 1.00× | 5.0 |
| lovell | 3 | 3 | 3 | 0 | 42,503 | 1.12× | 7.7 |
| gates-only | 3 | 3 | 3 | 0 | 34,852 | 0.92× | 4.7 |

- **Cost:** not refuted. `lovell` costs 1.12× `bare`, inside the 1.2× predicted; `gates-only`
  costs no more than `bare`. `lovell` costs more than `gates-only`, as predicted: the block
  adds about 4.5k tokens and 3 turns per task.
- **Quality:** nothing measured. Every arm resolved every task with no comment finding, so the
  tasks sit at the ceiling and cannot separate the arms.
- **Quota:** one run read under 1% of the subscription's usage.
- **For the full run:** harder tasks, where `bare` fails or adds comments some of the time,
  and several seeds per arm.

## Commands

```
uv run python bench/agents/pilot.py run --agent oracle
uv run python bench/agents/pilot.py run --agent claude --task slugify --arm bare
uv run python bench/agents/pilot.py report
```

## Changes after registration

None.
