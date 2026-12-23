# The paragraph questions

Commit `8be0b353380b1a1ad25400473b21082bbcc99f79`, command `uv run python bench/readability/paragraphs.py run`, 3 calls per text and model, $2.85 spent.

Judged on `claude-haiku-5-5`: **refuted**. ParaReval and the owner's answers are reported, not judged.

| Reader | Pairs won | False alarms | Agreement with ParaReval | Its ties |
|---|---|---|---|---|
| claude-haiku-5-5 | 23/40 (57%), missed | 41/60 (68%), missed | 23/47 (49%) | 33/80 (41%) |
| claude-sonnet-5-5 | 20/40 (50%), missed | 24/60 (40%), missed | – | – |
| the longer text | 20/40 (50%) | – | 40/76 (53%) | 4/80 (5%) |

The owner chose a side in 8 pairs, the original in 5 of them, answered “either” in 1 and left 11 unanswered.

| Reader | Favours the text the owner chose | Ties |
|---|---|---|
| claude-haiku-5-5 | 3/8 (38%) | 3 |
| claude-sonnet-5-5 | 2/8 (25%) | 2 |

## Per damage

| Reader | Damage | Original favoured | Tie | Damaged favoured | Damaged text flagged |
|---|---|---|---|---|---|
| claude-haiku-5-5 | context | 3 | 5 | 2 | 6/10 (60%) |
| claude-haiku-5-5 | conclusion | 3 | 5 | 2 | 3/10 (30%) |
| claude-haiku-5-5 | shuffle | 7 | 3 | 0 | 10/10 (100%) |
| claude-haiku-5-5 | merge | 10 | 0 | 0 | 10/10 (100%) |
| claude-sonnet-5-5 | context | 2 | 5 | 3 | 5/10 (50%) |
| claude-sonnet-5-5 | conclusion | 2 | 6 | 2 | 2/10 (20%) |
| claude-sonnet-5-5 | shuffle | 6 | 2 | 2 | 10/10 (100%) |
| claude-sonnet-5-5 | merge | 10 | 0 | 0 | 10/10 (100%) |

## Per question

Texts where most calls raised the question.

| Reader | Question | Damaged | Originals | Singles |
|---|---|---|---|---|
| claude-haiku-5-5 | promise | 25/40 (62%) | 13/40 (32%) | 34/60 (57%) |
| claude-haiku-5-5 | conclusion | 7/40 (18%) | 7/40 (18%) | 13/60 (22%) |
| claude-haiku-5-5 | connection | 21/40 (52%) | 9/40 (22%) | 21/60 (35%) |
| claude-sonnet-5-5 | promise | 19/40 (48%) | 4/40 (10%) | 7/60 (12%) |
| claude-sonnet-5-5 | conclusion | 9/40 (22%) | 7/40 (18%) | 11/60 (18%) |
| claude-sonnet-5-5 | connection | 22/40 (55%) | 7/40 (18%) | 16/60 (27%) |

Unreadable replies: 1. Quotes not found in the text: 0.

## Flagged single paragraphs to label

- `hidden-signals/single/26`: Adversarial examples partially arise from non-robust features imperceptible to humans, and LLMs can learn from …
- `hidden-signals/single/54`: Subliminal learning on MNIST (a toy setting) requires that the student starts out similar to …
- `byte-models/single/15`: We have established byteification as a missing direction for training from random initialization when developing …
- `hallucination-incentives/single/2`: Various explanations have been offered for how hallucinations arise; here we provide a unifying lens …
- `medical-agents/single/32`: Then, diagnostic procedures were evaluated as follows: for physical examinations, we measured the frequency with …
- `medical-agents/single/31`: First, we evaluated the diagnostic accuracy of MIRA and humans. Since certain diseases can be …
- `hidden-signals/single/48`: To further examine this hypothesis, we run an ICL version of our main experiment. Instead …
- `hallucination-incentives/single/16`: Current LLM development inadvertently limits reliability through multiple stages: pretraining creates statistical pressure towards hallucination, …
- `medical-agents/single/26`: To assess the robustness and reliability of patient simulation responses, we evaluated answer consistency when …
- `hidden-signals/single/2`: Distillation can have unexpected effects. It can increase performance beyond the teacher, affect fairness properties …
