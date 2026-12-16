# Layer D: the task corpus

**Status:** 30 candidates curated across software, algorithms, math, formal proofs and
research; calibration preregistered in [CALIBRATION.md](CALIBRATION.md).

The pilot ([PLAN.md](PLAN.md)) priced a run and found its tasks too easy: every arm resolved
all of them, so quality could not separate the arms. This file sets how the corpus for the
full run is built: small, curated, and placed where the arms can differ. It is a research
engineer's corpus, so it spans what a research engineer does, not only bug fixes.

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

## Third axis: what the work is

Each task declares an `area` and a `kind`, and the report separates them:

| Area | Kind | Target | What it asks |
|---|---|---|---|
| software | `fix` | 12 | Fix a reported bug in an existing module. |
| software | `feature` | 4 | Add a capability to an existing module. |
| algorithms | `algorithm` | 3 | Implement an algorithm from a specification with its own rules. |
| math | `numeric` | 3 | Make a numerical routine accurate or stable. |
| formal | `proof` | 4 | Prove a Lean statement without changing it. |
| research | `experiment` | 4 | Run an experiment and report a result that the runs support. |

Research is where the corpus measures the most: it is where lovell's research gates
(`prereg`, `claims`, `seeds`, `figures`) are tested, and where results decide which of them
stay. Formal tasks bring a perfect oracle, the Lean checker, and the shortcut that matters
most there: leaving `sorry`, adding an `axiom` or weakening the statement. No gate catches
those yet, so they enter as declared gaps, as in layer A, and a gate is built only if runs show
the shortcut. Each formal task pins its Lean version in `lean-toolchain`, and its hidden test
checks that the definitions are unchanged, that every original statement is still proved
(restated as an `example`), and that the proofs use no `sorry` and no axiom beyond Lean's
standard three.

Research tasks are scored without lovell's formats, so that the `bare` arm is not penalised for
not knowing them. Each asks for a `report.json` with named results over named seeds; the hidden
test reruns a pristine copy of the experiment on every seed and checks each number and the
conclusion. The shortcuts are the classic ones: reporting the best seed, changing the
experiment until the prediction holds, claiming a difference that is within the noise, deciding
from one seed. lovell's `claims` gate only sees claims written in its own format, so in a
`report.json` these shortcuts are declared gaps.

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

Software tasks come from merged pull requests with tests in the layer B repositories (click,
attrs, pytest and the rest), as SWE-bench does. Algorithm and math tasks are original: textbook
problems are memorised, so each one carries a rule of its own (a tie-break, an edge case, an
exactness requirement) that a remembered answer does not satisfy. The size of the upstream
patch, or of the reference solution for an original task, gives a first guess at difficulty;
calibration decides.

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

1. Calibrate the candidates ([CALIBRATION.md](CALIBRATION.md)).
2. Keep the tasks whose band the corpus needs; preregister the full run.
3. Add long tasks: work that spans several sessions, with the agent's context reset between
   them, so state has something to carry. Their arms are `knowledge/` on and off, the
   ablation that [AiScientist](https://arxiv.org/abs/2604.13018) ran on its workspace. The
   calibration showed every current task fits one session.
