# Layer C: does the review look beyond the diff?

**Status:** stopped after step 1 on 2026-12-29, by its own rule: today's review caught 16 of 16
planted errors. See [`results/planted.md`](results/planted.md). Step 2 was not run. Issue [#62](https://github.com/DilermandoQueiroz/lovell/issues/62).

## Question

Does `lovell review` with Codex miss errors that sit just outside the diff? If it does, does a
prompt that asks for the changed files to be read, or a higher reasoning effort, find more of
them without many more false alarms?

An adopter reported a review that answered "ok" without opening any file and missed a wrong
path one line outside the diff. We have not reproduced it. Two causes are untested: the prompt
never asks for a file to be opened, and `codex exec` runs at the model's default effort.

[`engineering.md`](../engineering.md) already plans layer C with bugs injected inside merged
diffs. This study asks a narrower question first, about errors the diff does not show, and does
not replace that plan. Its arms compare versions of the review with each other, not lovell with
other harnesses.

## Arms

| Arm | Prompt | Effort |
|-----|--------|--------|
| `today` | The shipped `review_prompt.md` | Not set: the model's default, `low` |
| `read` | [`prompt.md`](prompt.md): the shipped text, plus a request to read every changed file in full and a first line that lists the files opened | As `today` |
| `high` | As `today` | `high` |

Pinned: `gpt-6.3-astra`, which is what Codex picks when no model is named, and Codex CLI 0.180.0.
Each record holds the model, effort, CLI version and lovell commit. Every arm runs under a
profile that lets Codex read only the checkout, without network. Web search is off, which an
adopter's review does not do by itself.

`lovell review` would reject the `opened:` line, so the runner removes it before it parses the
answer. Adopting the prompt would need the same change in `src/`.

## Step 1: planted errors

[`cases.toml`](cases.toml) holds a small Python project and 12 changes to it.

- **8 planted errors.** Each change is right where the diff shows it and leaves an error the
  diff does not show: 4 in the same file, 4 in another file. `same-path` is the reported case, one
  line past the diff's context. Tests prove that each error is real and hidden from the diff.
- **4 clean twins.** Each shows the same diff as a planted change, but the code outside it is
  right. A reviewer that reads only the diff cannot tell the two apart.

Every case runs twice per arm, 72 reviews, in an order shuffled within each repeat.

**A catch** is a finding that names the place (within 3 lines of the error, or by the name of
the function or file that holds it) and the defect (a pattern fixed in the case). **A false
alarm** is any finding on a clean twin. An answer lovell cannot parse counts as no catch, and is
reported. **A file counts as opened** when the Codex log, not the answer, shows a line of it
that is not in the diff, from a command that names it or that printed 95% of it.

If `today` catches at least 90% of the planted errors, the study stops here.

## Step 2: pilot on real bugs

The cases come from [review-proven-bugs](https://github.com/garrytan/g-harness-evals/tree/main/docs/benchmarks/2026-12-review-proven-bugs)
(MIT, Copyright (c) 2026 Garry Tan) at commit `ad57a32`: merged pull requests with a bug that a later fix's
test proves, and clean ones.

**Sample, fixed before any result was read:**

1. Bugs: the 141 counted. Clean: the 48 counted, minus the 25 where a reviewer's comment was
   reproduced and confirmed as a real bug.
2. Leave out diffs above `review_max_lines` (1000), counted as lovell counts them, and commits
   that GitHub no longer serves.
3. Order each kind by sha256 of `lovell-review-pilot:` and the case's id. Take one per repository.
4. Review in blocks of 2 bugs and 1 clean, once per arm, up to 12 bugs and 6 clean. Stop at the
   usage limit below; only pull requests reviewed by every arm count.

**Isolation.** Codex sees a new repository with two commits, the base and the head, with neutral
messages: no history, remote or benchmark file. No code from these repositories is run.

**A catch** follows the benchmark: a finding within 3 lines of the lines the fix changed, that a
judge says describes the same bug. The judge is `claude -p`, another model family. It gets the fix's
diff and the findings of all arms shuffled together, without the arm. **A false alarm** is a
finding on a clean pull request, except within 3 lines of a line the benchmark marks as broken.

These bugs sit on lines their pull request changed, so this step asks whether reading more helps
on ordinary bugs. It says little about errors outside the diff. Their reviewer also saw the pull
request's title and description, which lovell does not send, so the rates are not comparable.

## The bar for changing the prompt

The full run, on real bugs, decides. The shipped prompt changes only if `read`, against `today`:

- catches at least 10 points more bugs, with the 95% interval above 0. The benchmark's longer
  review gained 3.5 points on Codex, which nobody could tell from chance; a smaller gain than 10
  would not pay for a second reading of every changed file.
- adds at most 0.5 findings per clean change, at the upper end of the 95% interval. The author
  must answer each finding, so at the bar an extra bug found costs at most 5 false alarms.

The same bar decides whether lovell recommends `high`. Neither step here can clear it. Step 1 can
rule an arm out: one that gains under 25 points on planted errors, or whose interval includes 0,
does not go to a full run.

## Prediction

- `today` catches fewer than half of the planted errors and opens no file in most reviews.
- `read` catches at least 30 points more, mostly in the same file: the prompt asks for changed
  files only.
- `high` catches at least 30 points more, in both places.
- Neither adds more than 0.5 findings per clean twin.

**Refuted if** `today` catches at least 90%: then the reported miss is not a habit. A cause is refuted
if its arm gains under 10 points on the planted errors.

## Analysis

Means over cases, with 95% bootstrap intervals that draw whole cases (10,000 draws, seed
20261229). Differences are paired by case. With 8 planted cases and 4 twins the intervals are
wide and only large effects show. The pilot reports the share of pull requests where two arms
differ, from which the size of the full run follows, at 80% power.

## Cost and stop rules

Codex runs on a subscription that other work shares. Six uncounted reviews of a throwaway
change priced the study: about 0.4% of the weekly allowance for one case in all three arms. In
them `today` opened no file in 2 of 2 reviews, and `read` claimed 12 files where the log shows 2.

The runner reads the plan's usage after each review and stops at 27% of the week, 20 points above
where the study began, or at 70% of the 5-hour window, or when Codex reports a limit. Use by other
work counts against the 20 points. A review stops after 20 minutes.

## Commands

```
uv run python bench/review/reviews.py --week 27 --out rows.jsonl
uv run python bench/review/marks.py --rows rows.jsonl
```

## Changes after registration

- 2026-12-29, after step 1. A review of this change found flaws that did not affect the result.
  The runner now drops the findings of a review that failed and stops when it cannot read the
  plan's usage; no review failed. The commands above name an output file, because the default one
  holds the published reviews and is not run again. The bar's "at most 5 false alarms" per extra
  bug holds when clean and buggy changes are equally common; it grows with the share of clean ones.
- 2026-12-29, after step 1. No rule changed. The sample of step 2 was drawn while step 1 ran, and
  none of its pull requests was reviewed. Its code is left out, since nothing ran with it.
