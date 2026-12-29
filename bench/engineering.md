# Engineering: red team and outcome

**Status:** preregistered, not run. Layers C and E of the software column in
[`PLAN.md`](PLAN.md).

## Question

Does lovell make coding agents produce better software per token than a free harness and
than a heavy, process-driven one?

It runs at two levels:

- **Public**: tasks from public repositories, the same for everyone. It backs any claim
  lovell makes about itself.
- **Personal**: the same protocol on the adopter's own repository, built automatically from
  its history, so each person can measure lovell on their own code in minutes.

## Arms

| Arm | What the agent gets |
|-----|---------------------|
| `bare` | The host harness and the task. Nothing else. |
| `heavy` | A process-driven skill stack (gstack), as its README installs it. |
| `lovell` | `PRINCIPLES.md`, the project's checks as one command, and the red-team review. |
| `lovell−review` | `lovell` without the red-team review. |
| `lovell−principles` | `lovell` without `PRINCIPLES.md`: checks and review only. |

Each arm runs on two harnesses (Claude Code and Codex), so a gain that holds on only one
is reported as harness-specific.

## Tasks

1. **Issues.** 10 closed issues from public Python libraries, each reset to the commit
   before its fix, with the fix's tests held out. The agent sees the issue text and the
   repository. The personal level mines the adopter's history the same way: commits that
   add a test failing on their parent become tasks.
2. **Planted bugs.** 10 merged diffs, each with one bug injected by mutation (off-by-one,
   swapped argument, dropped condition, leaked state), plus 5 decoys: clean diffs with no
   bug. The reviewer of each arm reviews all 15.

## Metrics

| Metric | Task |
|--------|------|
| Resolved: held-out tests pass and no existing test breaks | Issues |
| Regressions: a later test or a human reverts the change | Issues |
| Review recall: planted bugs found, by file and line | Planted bugs |
| Review precision: findings on decoys count as false positives | Planted bugs |
| Tokens per resolved task (API dollars as reference) | Both |
| Wall time and human interventions | Issues |

## Prediction

`lovell` resolves at least as many issues as `bare` at no more than 1.2× its tokens, and
beats `heavy` on resolved tasks per token. The red-team review raises recall on planted
bugs over `lovell−review` without more than one false positive per five decoys.

**Refuted if** `lovell` beats `bare` on no quality metric outside the 95% interval, or
costs more than 1.5× `bare` in tokens per resolved task. Then lovell shrinks to the parts
that did beat `bare`.

## Protocol

- 3 seeds per arm, task and harness. Report mean and 95% bootstrap interval.
- Task lists, arms and thresholds are fixed by this file before the first paid run.
  Changes after it are logged below with their date and reason.
- Every arm runs headless (`claude -p`, `codex exec`), so the benchmark works on a
  subscription as well as on an API key. Budgets are in tokens.
- A pilot of 3 tasks × all arms × 1 seed runs first and must fit in one subscription
  usage window. Its token table decides the full run.
- **Stop rules:** stop an arm on a task after 30 minutes or 500k tokens. Stop the full
  run if the pilot projects more than 20M tokens.
- Human judgments (regressions, interventions) are made blind to the arm.

## Changes after registration

- 2026-12-29, before any run. [`review/PLAN.md`](review/PLAN.md) preregisters a narrower study of
  layer C: whether `lovell review` misses errors outside the diff, and whether its prompt or its
  effort is the cause. It stopped after its first step: the review caught 16 of 16 planted
  errors. It has its own cases and arms. The tasks, arms and thresholds here do not
  change, and this plan has still not been run.
