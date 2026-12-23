# Questions about a good paragraph

**Status:** preregistered on 2026-12-23; the owner's ratings, the pilot and the run are pending.
Issue #33, after [`CHECKLIST.md`](CHECKLIST.md).

## Question

Can three questions about one paragraph tell a good paragraph from a damaged one, and do they
agree with a person?

`CHECKLIST.md` asked whether the first sentence states the main point. It flagged 64% of the
paragraphs of well written papers, because the guides do not define a good paragraph that way:

- Mensh and Kording, [*Ten simple rules for structuring papers*](https://doi.org/10.1371/journal.pcbi.1005619),
  rule 3: context, content, conclusion. The structure "reduces the chance that the reader will
  wonder 'Why was I told that?' (if the context is missing) or 'So what?' (if the conclusion is
  missing)". In a paragraph, "the first sentence defines the topic or context" and "the last
  sentence provides the conclusion to be remembered".
- Williams, *Style: Toward Clarity and Grace* (1995), chapters 5 and 6: a paragraph is a short
  opening, the issue, of one or more sentences, and a discussion. "The issue promises; the
  discussion delivers." The sentence with the point sits at the end of the issue or at the end
  of the discussion.
- Gopen and Swan, [*The Science of Scientific Writing*](https://www.americanscientist.org/blog/the-long-view/the-science-of-scientific-writing),
  American Scientist, 1990: "Put in the topic position the old information that links backward;
  put in the stress position the new information you want the reader to emphasize."

## The questions

One call per paragraph, seen alone, asks all three; the prompt is
[`paragraphs_prompt.md`](paragraphs_prompt.md). Its one example is our own.

| Question | Asks | Raises a fault when |
|----------|------|---------------------|
| `promise` | What does the opening promise, and does the rest deliver it? | there is no promise, or it is not delivered |
| `conclusion` | Which sentence carries the conclusion? | no sentence is quoted, or the quote is not in the paragraph |
| `connection` | Which sentences do not connect to what came before? | a quoted sentence is in the paragraph, after the first |

A quote counts when at least 4 of its words, and all of them, occur in the paragraph in that
order, ignoring case and punctuation. The conclusion may sit anywhere.

## Texts

**Sources.** Ten research articles in `paragraphs/<id>/`, none of them in `corpus/`: the 10
most recent articles of *Nature* on Europe PMC on 2026-12-22 that are CC-BY 4.0, have "AI",
"artificial intelligence" or "language models" in the title, and are not mainly laboratory
biology, since a person has to judge the paragraphs alone. The last rule left out two. *Nature* edits what it
publishes, and all ten came out in 2026. The article XML was converted to plain LaTeX with a
small script: citations and bracketed references to figures were removed, and prompts and model
outputs printed in full by one article were left out. Nothing is disguised, because no question
asks for a fact.

**Eligible paragraphs.** As in `CHECKLIST.md`, at least 3 sentences and not a caption. Also
left out: paragraphs with a formula, those that end in a colon, and those where a removed
citation left a hole. 451 remain.

**Pairs.** 40 pairs, 10 per damage, in `paragraphs/pairs.toml`:

| Damage | How | Definition it breaks |
|--------|-----|----------------------|
| `context` | the opening sentence, or the first two, is removed | "Why was I told that?" |
| `conclusion` | the closing 1 to 3 sentences that state the conclusion are removed | "So what?" |
| `shuffle` | the sentences are reordered by seed; no two neighbours stay together | old before new |
| `merge` | the first 1 or 2 sentences of a paragraph on another subject of the same article are added at the end | one promise, delivered |

Moving the point to the end is not a damage here. The paragraphs were chosen by hand, by the
agent that built this benchmark, so that the damage applies: the removed sentences do hold the
context or the conclusion, and what is left has no typo, no broken grammar and no opening that
points back at a missing sentence. Every pair was read in full.

**Singles.** 60 undamaged paragraphs, 6 per source, drawn by seed from all eligible ones. Nobody
selected them, so they stand for real use; the pairs use only paragraphs that were not drawn.

**Length.** A removal shortens the text and a merge lengthens it. The model never sees two
versions together, so it cannot compare lengths; the owner can. Median length of the damaged
text against the original: `context` 82%, `conclusion` 78%, `shuffle` 100%, `merge` 136%. The
rule "the longer text is better" wins the 20 removals, loses the 10 merges and ties the 10
shuffles, so it scores 50% and passes no bar. Its score is reported beside the models, also
against the owner's answers.

## The owner's ratings

20 of the 40 pairs, 5 per damage, are drawn by seed. The owner of the repository sees them one
at a time, with the sides and the order random and 10 originals on each side, and chooses A, B
or "either". He is told neither the damages, nor the sources, nor which text is the original.
`paragraphs.py sheet` writes the pairs and, apart, their key. His answers go to
`paragraphs/ratings.toml` before any model call; the runner refuses to start without them.

## Scoring

Each text gets 3 calls per model.

- **Fault score of a text:** for each question, the share of calls that raised a fault, summed
  over the three questions, from 0 to 3.
- **Pair:** the questions favour the text with the lower fault score. Equal scores are a tie.
- **Flag on one paragraph:** some question raised a fault in most of its calls.
- **Unreadable replies** are dropped. A text with fewer than 2 readable calls is undecided: its
  pair is a tie and, if single, it counts as flagged.

A tie is never a win, neither against the damage nor against the owner: a check that says
nothing about a pair did not help.

## Prediction

Judged on `claude-haiku-5-5`, the weak reader; `claude-sonnet-5-5` answers the same calls as a
comparison. All three must hold:

1. **Pairs.** The questions favour the original in at least 30 of the 40 pairs (75%), and in at
   least 5 of the 10 of each damage.
2. **False alarms.** At most 6 of the 60 singles are flagged (10%).
3. **Owner.** The questions favour the text he chose in at least 75% of the pairs where he chose
   one, and he chose one in at least 13 of the 20.

Why these numbers:

- **30 of 40.** A coin reaches it once in 900 tries. A check that is right 80% of the time
  passes with probability 0.84, one that is right 70% of the time with 0.31.
- **5 of 10 per damage.** It stops a check that misses one kind of damage from passing on the
  others. A check that is right 80% of the time on every damage fails it with probability 0.03.
- **6 of 60.** The bar of `CHECKLIST.md`. A check with a true rate of 5% passes with probability
  0.97, one with 20% with 0.03.
- **75% of 13 or more.** With 13 to 20 decided pairs, a coin passes with probability below 0.05.
  With 12 it would not, so fewer than 13 cannot confirm the questions.

## Refuted if

Any of the three bars is missed. If the owner's bar is missed the questions fail, even when
they catch the planted damage. If he decides fewer than 13 pairs the result is reported as
inconclusive on that bar, and the questions still do not pass.

Reported, not judged:

- **Flags on damaged texts.** The bars above can be met by a check that ranks two versions and
  still misses most damaged paragraphs seen alone. If fewer than half of the 40 damaged texts
  are flagged, the result is only that the questions compare two versions, not that they can
  check one paragraph.
- **The owner against the damage.** How often he chose the original. If he often prefers the
  damaged text, the damages are not what a reader minds, and bar 1 says little.
- Each question alone, each damage, the originals of the pairs, and quotes that are not in the
  text.
- Up to 10 flagged singles, drawn by seed, read by hand and labelled fair or not. Published
  paragraphs can have real faults, so the false alarm rate is an upper bound.

## Limits

- The questions and the damages come from the same definitions, so bar 1 shows that a model can
  apply the definitions, not that they are right. Only the owner's ratings test that, and he is
  one person.
- The pairs were chosen because their structure is clear, so they are easier than average.
- The builder is a Claude model, as are both readers. The seeds and the runner are fixed here to
  limit what that can bias.

## Cost and stop rules

No model call happens before the owner's answers are recorded. Then a pilot runs one source,
`warm-models`, one call per text and model. The full run, 140 texts, 2 models and 3 calls, or
840 calls, goes ahead only if the pilot projects less than $5 for both models. The pilot's calls
count as the first calls of the full run.

After the pilot the questions, the scoring and the bars do not change. If more than 10% of its
replies are unreadable, only the instructions on the reply format may be fixed; the change is
logged below and the pilot runs again.

## How to run

```
uv run python bench/readability/paragraphs.py sheet --out <directory outside the repository>
uv run python bench/readability/paragraphs.py pilot --source warm-models
uv run python bench/readability/paragraphs.py run
```

## Changes

None.
