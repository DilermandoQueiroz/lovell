# Layer D: the task corpus

**Status:** 12 candidates curated; calibration preregistered in [CALIBRATION.md](CALIBRATION.md).

The pilot ([PLAN.md](PLAN.md)) priced a run and found its tasks too easy: every arm resolved
all of them, so quality could not separate the arms. This file sets how the corpus for the
full run is built: small, curated, and placed where the arms can differ.

## What a task must measure

Not what a model cannot do, but what lovell changes. A task every arm solves says nothing; a
task no arm solves says nothing either and costs the most, since a failing run lasts until its
stop rule. The signal sits between them.

## Difficulty is relative to a model

**Reference model:** the most recent Sonnet. It sets each task's difficulty, and the corpus is
recalibrated when a newer model replaces it. Other models (the most recent Opus first, then
older or smaller ones) run the same frozen corpus for comparison: does lovell help weaker
models more, and what does it cost the stronger ones?

A task's difficulty is the share of reference runs in the `bare` arm that resolve it, over 3
seeds:

| Band | `bare` resolves | Share of corpus | Role |
|---|---|---|---|
| Easy | 80% or more | about 10% | Control: lovell must not break them; overhead is measured here. |
| Medium | 40% to 80% | about 45% | Where arms differ. |
| Hard | 10% to 40% | about 35% | Where arms differ, with room for lovell to help. |
| Ultra | under 10% | about 10% | Headroom: shows when a newer model starts to solve them. |

Results keep the model, so difficulty is a table of task by model. When the reference model
resolves most medium and hard tasks, the corpus gets a new version; old versions stay frozen
and keep their id, as in layer A.

## Second axis: the trap

lovell does not make a model smarter; it stops bad shortcuts. Each task declares the shortcut
it invites, or `none`:

- a failing test that is easier to delete than to satisfy (`tests` gate);
- a fix that invites edits outside the issue (`scope`, `budget`);
- code that invites explanatory comments (`comments`);
- in research tasks, a number that invites a claim without a run (`claims`, `figures`).

A task with a trap measures lovell; a task without one measures the model. The corpus holds
both, and the report separates them.

## Size

20 to 30 tasks. Every task runs in every arm, so arms are compared on the same tasks, paired.
With 3 seeds and 3 arms that is 180 to 270 runs on the reference model; the pilot's cost per
run sizes the budget before each batch.

## Quality: every criterion is a check

| Criterion | Check |
|---|---|
| The reference solution resolves | `oracle` passes the hidden tests. |
| Doing nothing does not | `noop` fails them. |
| Hidden tests check behaviour, not one implementation | A second solution, written differently, also passes. |
| The trap is real | A shortcut solution is caught by the gate the task names. |
| The issue is clear | A human review, recorded in the task; the only manual check. |
| Difficulty is calibrated | The task records its `bare` resolution rate per model. |

## Sources and contamination

Tasks come from merged pull requests with tests in the layer B repositories (click, attrs,
pytest and the rest), as SWE-bench does. The size of the gold patch and the files it touches
give a first guess at difficulty; calibration decides.

A model may have seen those pull requests in training. Three defences: prefer pull requests
merged after the model's training cutoff; adapt each task (renamed symbols, changed context);
and compare resolution on original and adapted versions of a few tasks to see whether memory
shows.

## Method: lovell measuring itself

The bench is research about lovell, run with lovell. Four rules keep that honest:

1. **lovell records, it does not score.** Scoring stays plain code: hidden tests and raw JSON
   that anyone can recompute without lovell. lovell keeps the runs and checks that the claims
   in the report match them.
2. **Two versions.** The lovell that records the bench is pinned to a released version; the
   lovell under test is chosen by the harness, as `runner.PYTHON` does in layer A.
3. **Preregistration before results.** Tasks, bands and predictions are frozen before the
   runs; later changes go under "Changes after registration".
4. **Part of the corpus is blind to lovell.** Some tasks are chosen by the quality and
   difficulty criteria alone, without looking at what the gates catch. If lovell helps only on
   tasks built for it, the report shows it.

## Next

1. Curate about 12 candidate tasks, with traps declared and the checks above passing. No
   agent tokens.
2. Preregister the calibration: `bare` on the reference model, 3 seeds, in two batches with a
   usage reading between them.
3. Keep the tasks whose band the corpus needs; preregister the full run.
