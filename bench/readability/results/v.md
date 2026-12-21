# Part V: the weak-reader quiz

Commit `6f8c6cd1ab08fe4154b071b6d10ba6db98734346`, command `uv run python bench/readability/quiz.py run`, reader `claude-haiku-5-5`, 3 calls each, $0.19 spent.

Scores are the share of kept questions answered right, mean of the calls. In brackets: the difference to the reference, in questions. ✓ means a degradation scored lower, or a decoy stayed within 1 question.

| Reference | Kept | Ref | D1 | D2 | D3 | D4 | D5 | K1 | K2 | K3 | Lead ref | Lead D4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agent-recipients | 10/10 | 100% | 100% (+0.0) ✗ | 100% (+0.0) ✗ | 100% (+0.0) ✗ | 100% (+0.0) ✗ | 100% (+0.0) ✗ | 100% (+0.0) ✓ | 100% (+0.0) ✓ | 100% (+0.0) ✓ | 80% | 80% |
| contrast-astro | 10/10 | 100% | 97% (-0.3) ✓ | 100% (+0.0) ✗ | 100% (+0.0) ✗ | 97% (-0.3) ✓ | 100% (+0.0) ✗ | 97% (-0.3) ✓ | 100% (+0.0) ✓ | 100% (+0.0) ✓ | 80% | 90% |
| selforg-mnist | 10/10 | 100% | 97% (-0.3) ✓ | 100% (+0.0) ✗ | 90% (-1.0) ✓ | 100% (+0.0) ✗ | 100% (+0.0) ✗ | 100% (+0.0) ✓ | 100% (+0.0) ✓ | 100% (+0.0) ✓ | 87% | 83% |
| tie-handling | 10/10 | 100% | 100% (+0.0) ✗ | 100% (+0.0) ✗ | 100% (+0.0) ✗ | 100% (+0.0) ✗ | 100% (+0.0) ✗ | 100% (+0.0) ✓ | 100% (+0.0) ✓ | 100% (+0.0) ✓ | 90% | 90% |
| video-gap | 10/10 | 100% | 97% (-0.3) ✓ | 100% (+0.0) ✗ | 90% (-1.0) ✓ | 100% (+0.0) ✗ | 100% (+0.0) ✗ | 100% (+0.0) ✓ | 100% (+0.0) ✓ | 100% (+0.0) ✓ | 100% | 90% |

Degraded below reference: 6/25 (24%, needs 80%). Decoys within 1 question: 15/15 (needs all). Prediction V **refuted**.
