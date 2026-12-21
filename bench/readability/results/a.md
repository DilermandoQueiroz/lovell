# Part A: the `terms` gate on the corpus

Commit `50daa59b8939d6a78f97d5ae28a098c19ae06b11`, command `uv run python bench/readability/terms_bench.py`.

| Reference | D1 | D3 | acronym | Recall | reference | K1 | K2 | K3 | verb | expanded | Decoys flagged |
|---|---|---|---|---|---|---|---|---|---|---|---|
| agent-recipients | caught | missed | caught | 2/3 | flagged (0 new) | flagged (0 new) | flagged (0 new) | flagged (0 new) | flagged (0 new) | flagged (0 new) | 6/6 |
| contrast-astro | caught | missed | caught | 2/3 | flagged (0 new) | flagged (0 new) | flagged (0 new) | flagged (0 new) | flagged (0 new) | flagged (0 new) | 6/6 |
| selforg-mnist | caught | missed | caught | 2/3 | flagged (0 new) | flagged (0 new) | flagged (0 new) | flagged (0 new) | flagged (0 new) | flagged (0 new) | 6/6 |
| tie-handling | caught | missed | caught | 2/3 | flagged (0 new) | flagged (0 new) | flagged (0 new) | flagged (0 new) | flagged (0 new) | flagged (0 new) | 6/6 |
| video-gap | caught | missed | caught | 2/3 | flagged (0 new) | flagged (0 new) | flagged (0 new) | flagged (0 new) | flagged (0 new) | flagged (0 new) | 6/6 |

Total: 10/15 flaws caught (recall 0.667), 30/30 decoys flagged.
Decoys with a finding their reference does not have: 0/30. A cell reads flagged or clean, then the count of such new findings.
Prediction A refuted.
