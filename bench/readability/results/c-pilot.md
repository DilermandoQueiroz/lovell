# Part C: the reader pass

Reader: `gpt-6.3-astra` (reasoning `low`) through `codex exec`. Commit `88eaf853c3b98d6703c413ca89edbc759cc08c33, 88eaf853c3b98d6703c413ca89edbc759cc08c33-dirty`.

Runs: `uv run python bench/readability/reader.py run --reference video-gap --calls 1 --jobs 4`. Scored: `uv run python bench/readability/reader.py report --name c-pilot --run uv run python bench/readability/reader.py run --reference video-gap --calls 1 --jobs 4`.

Verdict: **not held, not refuted**.

Spent $4.54 over 27 calls, $0.168 per call; the full part C, 405 calls, projects to $68.03.

| Arm | Calls | Failed | Recall | False alarms per text | Cost |
|---|---|---|---|---|---|
| fresh | 9 | 0 | 100% | 12.50 | $1.53 |
| bare | 9 | 0 | 80% | 20.50 | $1.40 |
| context | 9 | 0 | 80% | 9.75 | $1.61 |

Recall by degradation:

| Arm | D1 | D2 | D3 | D4 | D5 |
|---|---|---|---|---|---|
| fresh | 100% | 100% | 100% | 100% | 100% |
| bare | 100% | 100% | 100% | 100% | 0% |
| context | 100% | 0% | 100% | 100% | 100% |

False alarms per text:

| Arm | reference | K1 | K2 | K3 |
|---|---|---|---|---|
| fresh | 13.00 | 16.00 | 10.00 | 11.00 |
| bare | 20.00 | 20.00 | 22.00 | 20.00 |
| context | 10.00 | 11.00 | 9.00 | 9.00 |

By reference (recall / false alarms per text):

| Arm | video-gap |
|---|---|
| fresh | 100% / 12.50 |
| bare | 80% / 20.50 |
| context | 80% / 9.75 |
