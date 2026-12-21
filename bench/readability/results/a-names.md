# Part A: the `terms` gate on the corpus, forbidden names only

Commit `2e704584626521ea08e90e878373c5c1d39c2667-dirty`, command `uv run python bench/readability/terms_bench.py`.

| Reference | D1 | D3 | Recall | reference | K1 | K2 | K3 | verb | Decoys flagged |
|---|---|---|---|---|---|---|---|---|---|
| agent-recipients | caught | missed | 1/2 | clean (0 new) | clean (0 new) | clean (0 new) | clean (0 new) | clean (0 new) | 0/5 |
| contrast-astro | caught | missed | 1/2 | clean (0 new) | clean (0 new) | clean (0 new) | clean (0 new) | clean (0 new) | 0/5 |
| selforg-mnist | caught | missed | 1/2 | clean (0 new) | clean (0 new) | clean (0 new) | clean (0 new) | clean (0 new) | 0/5 |
| tie-handling | caught | missed | 1/2 | clean (0 new) | clean (0 new) | clean (0 new) | clean (0 new) | clean (0 new) | 0/5 |
| video-gap | caught | missed | 1/2 | clean (0 new) | clean (0 new) | clean (0 new) | clean (0 new) | clean (0 new) | 0/5 |

Total: 5/10 flaws caught (recall 0.5), 0/25 decoys flagged.
Decoys with a finding their reference does not have: 0/25. A cell reads flagged or clean, then the count of such new findings.
Prediction A refuted.
