# Benchmark v0: engineering

**Status:** preregistered, not run.

## Question

Does the stack make coding agents produce better software per token than a free harness
and than a heavy, process-driven one?

## Arms

| Arm | What the agent gets |
|-----|---------------------|
| `bare` | The host harness and the task. Nothing else. |
| `heavy` | A process-driven skill stack (gstack), as its README installs it. |
| `stack` | `PRINCIPLES.md`, the project's checks as one command, and the red-team review. |
| `stack−review` | `stack` without the red-team review. |
| `stack−principles` | `stack` without `PRINCIPLES.md`: checks and review only. |

Each arm runs on two harnesses (Claude Code and Codex), so a gain that holds on only one
is reported as harness-specific.

## Tasks

1. **Issues.** 10 closed issues from real Python libraries, each reset to the commit before
   its fix, with the fix's tests held out. The agent sees the issue text and the repository.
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
| Tokens and dollars per resolved task | Both |
| Wall time and human interventions | Issues |

## Prediction

`stack` resolves at least as many issues as `bare` at no more than 1.2× its tokens, and
beats `heavy` on resolved tasks per dollar. The red-team review raises recall on planted
bugs over `stack−review` without more than one false positive per five decoys.

**Refuted if** `stack` beats `bare` on no quality metric outside the 95% interval, or costs
more than 1.5× `bare` per resolved task. Then the stack shrinks to the parts that did beat
`bare`.

## Protocol

- 3 seeds per arm, task and harness. Report mean and 95% bootstrap interval.
- Task lists, arms and thresholds are fixed by this file before the first paid run.
  Changes after it are logged below with their date and reason.
- A priced pilot of 3 tasks × all arms × 1 seed runs first. Its spend table decides the
  full run.
- **Stop rules:** stop an arm on a task after 30 minutes or $5. Stop the full run if
  the pilot projects more than $300.
- Human judgments (regressions, interventions) are made blind to the arm.

## Changes after registration

None.
