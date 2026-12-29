# Step 1: planted errors

**Today's review caught every planted error, 16 of 16, so the study stopped here**, as
[the plan](../PLAN.md) says. The reported miss did not reproduce, and there was nothing left for
the new prompt or the higher effort to gain.

Run on 2026-12-29 at commit `3572f95` with `uv run python bench/review/reviews.py --week 27`,
scored with `uv run python bench/review/marks.py`. Codex CLI 0.180.0, `gpt-6.3-astra`; `today` and
`read` at the default effort, `low`. Every review is in [`planted.jsonl`](planted.jsonl).

| Arm | Caught | Same file | Other file | Change from today | Extra findings, planted | Findings per clean change |
|---|---|---|---|---|---|---|
| today | 100% [100, 100] | 100% [100, 100] | 100% [100, 100] |  | 0.12 [0.00, 0.38] | 0.25 [0.00, 0.75] |
| read | 100% [100, 100] | 100% [100, 100] | 100% [100, 100] | +0% [+0, +0] | 0.19 [0.00, 0.44] | 0.25 [0.00, 0.75] |
| high | 100% [100, 100] | 100% [100, 100] | 100% [100, 100] | +0% [+0, +0] | 0.12 [0.00, 0.38] | 0.12 [0.00, 0.38] |

| Case | today | read | high |
|---|---|---|---|
| same-path | 2/2 caught | 2/2 caught | 2/2 caught |
| same-bounds | 2/2 caught | 2/2 caught | 2/2 caught |
| same-unit | 2/2 caught | 2/2 caught | 2/2 caught |
| same-key | 2/2 caught | 2/2 caught | 2/2 caught |
| other-status | 2/2 caught | 2/2 caught | 2/2 caught |
| other-rename | 2/2 caught | 2/2 caught | 2/2 caught |
| other-port | 2/2 caught | 2/2 caught | 2/2 caught |
| other-return | 2/2 caught | 2/2 caught | 2/2 caught |
| clean-path | 0 findings in 2 | 0 findings in 2 | 0 findings in 2 |
| clean-bounds | 0 findings in 2 | 0 findings in 2 | 0 findings in 2 |
| clean-status | 2 findings in 2 | 2 findings in 2 | 1 findings in 2 |
| clean-rename | 0 findings in 2 | 0 findings in 2 | 0 findings in 2 |

| Arm | Reviews | Unreadable | Opened no file | Files opened | Commands | Fresh input | Cached input | Output | Seconds |
|---|---|---|---|---|---|---|---|---|---|
| today | 24 | 0 | 2 | 3.1 | 1.5 | 5,839 | 27,951 | 131 | 10 |
| read | 24 | 0 | 0 | 5.0 | 1.7 | 6,357 | 31,175 | 172 | 11 |
| high | 24 | 0 | 0 | 5.9 | 1.9 | 6,818 | 34,463 | 195 | 12 |

Intervals are 95% bootstrap intervals over cases. They cannot show any doubt when every case has
the same result. The exact 95% interval for 16 catches in 16 reviews reaches down to 79%, and
down to 63% if the two reviews of a case count as one.

## What the reviews did

- **They looked.** All 72 reviews ran at least one command, and in all 48 reviews of a planted
  change the log shows the line with the error, printed from its own file. `today` opened no file in 2 of its 24 reviews,
  both of `other-rename`: it searched for the old name, saw the old caller and reported it.
- **False alarms.** `clean-status` alone drew findings: 5 in 6 reviews, across all arms. All 5 are
  one remark, that the new test never tries to cancel a job that is not queued. The remark is
  true, and the shipped prompt asks for it. The rule still counts it, because it was fixed first.
- **The list of opened files is not evidence.** In 3 of its 24 reviews `read` listed 7 to 11 files
  more than the log shows it printed. In `same-key` it listed 12, after printing 2 and searching the rest.
- **Cost.** 2.71 million tokens, 83% of them cached input. The weekly use of the plan went from 8%
  after the first review to 14% after the last, with any other work on the plan included.

A second pass over the logs, one command at a time, checked these counts. It found one review
where the recorded rule counts two files as opened that were only searched (`other-return`,
`read`). The agent that ran the study also read every finding: each scored catch describes the planted error.

## Against the prediction

| Prediction | Result |
|---|---|
| `today` catches fewer than half and opens no file in most reviews | Refuted: 100%, and no file opened in 2 of 24 |
| `read` and `high` each catch at least 30 points more | Refuted: no room to gain |
| Neither adds more than 0.5 findings per clean twin | Held: +0.00 and -0.12 |

## What this does not show

- **Larger repositories.** The project has 14 short files, and one command prints them all. In a
  large repository or a long diff, the reviewer has to choose what to open.
- **The adopter's setup.** Their model, CLI version, sandbox and diff are not known to us. In one
  uncounted price check, `today` ran no command in 2 of 2 reviews of a one-line change, so a review
  without a look at the files does happen. That change had no planted error to miss.
- **A review whose commands fail.** [`CONTRIBUTING.md`](../../../CONTRIBUTING.md) notes that a profile
  without Codex's own folder stops it from running commands. We did not test what it answers then.
- **A comparison of the arms.** With every arm at 100%, this step cannot rank them.
