# Questions about a good paragraph

**Status:** run on 2026-12-23; the questions are refuted, see [Result](#result). The plan was
preregistered the same day and amended twice before any model call and once after the pilot, see
[Changes](#changes).
Issue #33, after [`CHECKLIST.md`](CHECKLIST.md).

## Question

Can three questions about one paragraph tell a good paragraph from a damaged one?

Whether they agree with a person is reported and not judged, because no ratings we have can
settle it.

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
on the published ratings, where it agrees with the reader in 40 of the 76 pairs that differ in
length.

## The owner's ratings

20 of the 40 pairs, 5 per damage, are drawn by seed. The owner of the repository sees them one
at a time, with the sides and the order random and 10 originals on each side, and chooses A, B
or "either". He is told neither the damages, nor the sources, nor which text is the original.
`paragraphs.py sheet` writes the pairs and, apart, their key. His answers are
in `paragraphs/ratings.toml`.

He rated 9 pairs and stopped, because reading them was tiring. He chose a side in 8 and answered
"either" in one; 11 have no answer. In the 8 he chose the original 5 times and the damaged text
3 times, in pairs 1, 3 and 8 of the sheet. This is reported and decides nothing.

On pair 6 he wrote that he does not like citing like this, that the citations are wrong and that
he does not like the use of "()". The published article prints that paragraph with a bare link in
round brackets, "in Docker (https://www.docker.com/)", so the brackets are not ours. Our
conversion removed two superscript citations from it, after "HAPI-FHIR instance" and
"fhir.resources", and left no gap. The 100 paragraphs in use were compared with the article XML:

- 5 have a link in round brackets, all printed that way.
- Citations and figure references were removed without leaving empty brackets or stray
  punctuation. In pair 11 the printed sentence reads "encoded as²³ as the discrete units".
  Without its citation number the double "as" looked like a typo, so a comma now stands there.
- One single, in `medical-privacy`, shows a superscript as "10^−4".

The other texts are as converted.

## Published ratings

[ParaReval](https://github.com/JourdanL/parareval) (Jourdan et al.,
[arXiv 2506.04772](https://arxiv.org/abs/2506.04772)) shows people who read and write NLP papers
a paragraph, an instruction to revise it and two revisions by language models. For the
instructions of its class "Rewriting medium" they answer "Which model improves the readability
and structure the most?" with A, B, both or none. `paragraphs.py fetch` downloads it and prints
the counts below.

**Which pairs.** 401 have an answer A or B. In 162 of them only one revision followed the
instruction, and the annotator chose that one 160 times. Our questions never see the
instruction, so those pairs are left out. Also left out, as for the articles: revisions with
fewer than 3 sentences, with a formula, with a line break or ending in a colon. 191 pairs from
80 paragraphs remain. One pair per paragraph is drawn by seed, so that the 80 are independent.
"Rewriting heavy" would add 90 pairs before these filters, but it asks about "readability and
clarity", and nobody rated any of its pairs twice.

**What is stored.** `paragraphs/parareval.toml` holds the pair ids, the commit and the checksums.
The repository of the dataset is CC0, its copy on Hugging Face says CC-BY-NC 4.0, and the
paragraphs come from other people's papers, so none of its text is committed. Replies quote it,
so they stay in the ignored cache, and only the faults, the cost and the hash of each prompt are
committed.

**What it can show.** Little about structure. The agent that built this benchmark read 20 of the
80 pairs, drawn by seed 1, without their ratings. In 17 the two revisions make the same points
in the same order and differ in wording. In 3 (ids 3260, 3660 and 4520) a point is dropped or
the opening is different. If the rest are alike, about 12 of the 80 pairs differ in what the
questions ask about. A check that reacts only to structure would then tie on most pairs and end
undecided, and one that decides many is reacting mostly to wording. High agreement would not show
that the questions are right about structure, and low agreement would not show that they are
wrong. So ParaReval is reported and never judged.

**How to read it.** Between two people who both chose a side, 29 of 34 pairs agree (85%), and 14
of 18 (78%) among pairs that pass our filters. A coin gives 50%.

## Scoring

Each text gets 3 calls per model.

- **Fault score of a text:** for each question, the share of calls that raised a fault, summed
  over the three questions, from 0 to 3.
- **Pair**, planted or published: the questions favour the text with the lower fault score.
  Equal scores are a tie.
- **Flag on one paragraph:** some question raised a fault in most of its calls.
- **Unreadable replies** are dropped. A text with fewer than 2 readable calls is undecided: its
  pair is a tie and, if single, it counts as flagged.

On the 40 pairs a tie is never a win: one text has a planted damage, and a check that says nothing
about it did not help. On the published ratings nothing was planted and silence can be right, so
ties are left out of the agreement and reported beside it.

## Prediction

Judged on `claude-haiku-5-5`, the weak reader; `claude-sonnet-5-5` answers the same calls on
the articles as a comparison. Both must hold:

1. **Pairs.** The questions favour the original in at least 30 of the 40 pairs (75%), and in at
   least 5 of the 10 of each damage.
2. **False alarms.** At most 6 of the 60 singles are flagged (10%).

Why these numbers:

- **30 of 40.** A coin reaches it once in 900 tries. A check that is right 80% of the time
  passes with probability 0.84, one that is right 70% of the time with 0.31.
- **5 of 10 per damage.** It stops a check that misses one kind of damage from passing on the
  others. A check that is right 80% of the time on every damage fails it with probability 0.03.
- **6 of 60.** The bar of `CHECKLIST.md`. A check with a true rate of 5% passes with probability
  0.97, one with 20% with 0.03.

## Refuted if

Either bar is missed. If both hold, the result is "not refuted, not confirmed by people", and the
questions are not adopted into lovell.

Reported, not judged:

- **Flags on damaged texts.** The bars above can be met by a check that ranks two versions and
  still misses most damaged paragraphs seen alone. If fewer than half of the 40 damaged texts
  are flagged, the result is only that the questions compare two versions, not that they can
  check one paragraph.
- **The owner.** How often he chose the original, 5 of 8, and how often the questions favour the
  text he chose. If a reader often prefers the damaged text, the damages are not what he minds,
  and bar 1 says little. Eight pairs cannot settle that.
- **ParaReval.** Out of the 80 pairs, how often the questions favour one text, and how often that
  is the one the annotator chose. Only Haiku reads them.
- Each question alone, each damage, the originals of the pairs, and quotes that are not in the
  text.
- Up to 10 flagged singles, drawn by seed, read by hand and labelled fair or not. Published
  paragraphs can have real faults, so the false alarm rate is an upper bound.

## Limits

- The questions and the damages come from the same definitions, so bar 1 shows that a model can
  apply the definitions, not that they are right. The owner's ratings were meant to test that
  and are too few.
- The revisions in ParaReval were written by language models from an instruction, so a
  preference can come from the wording, or from how well the instruction was followed, and not
  from the structure. The papers are all on NLP. Preference is subjective, and one annotator
  rated 44 of the 80 pairs.
- Some of its texts carry damage from PDF extraction, in both versions alike.
- The pairs were chosen because their structure is clear, so they are easier than average.
- The builder is a Claude model, as are both readers. The seeds and the runner are fixed here to
  limit what that can bias.

## Cost and stop rules

No model call happens before the owner's answers and this amendment are committed. Then a pilot
runs one source, `warm-models`, and the first 5 pairs of ParaReval, one call per text and model.
The full run is 1,320 calls: 3 per text, 420 on the articles for each model and 480 on ParaReval
for Haiku. It goes ahead only if the pilot projects less than $5 for both models and all parts,
and its calls count as the first calls of the full run. Haiku reads the articles first, since only
that decides the verdict, then ParaReval; Sonnet comes last. The runner stops before a step that
would bring the spend, pilot included, to $5.

After the pilot the questions, the scoring and the bars do not change. If more than 10% of its
replies are unreadable, only the instructions on the reply format may be fixed; the change is
logged below and the pilot runs again.

## How to run

```
uv run python bench/readability/paragraphs.py sheet --out <directory outside the repository>
uv run python bench/readability/paragraphs.py fetch
uv run python bench/readability/paragraphs.py pilot --source warm-models
uv run python bench/readability/paragraphs.py run
```

## Pilot

Commit `2f7c14e`, [`results/paragraphs-pilot.json`](results/paragraphs-pilot.json): 52 calls,
$0.24, no unreadable reply. The full run was projected at $6.43, above the $5 limit:

| Part | Haiku | Sonnet |
|------|-------|--------|
| Articles, 140 texts | $0.41 | $3.55 |
| ParaReval, 160 texts for Haiku and 80 for Sonnet | $0.49 | $1.98 |

Sonnet was then removed from ParaReval, for cost alone; see the third amendment. The same replies,
without its 10 on ParaReval, now project $4.45, and `results/paragraphs-pilot.json` holds that
projection. Those 10 calls count as spent.

## Result

Commit `8be0b35`, `uv run python bench/readability/paragraphs.py run`;
[`results/paragraphs.md`](results/paragraphs.md). 1,320 calls, $2.85 with the pilot, one
unreadable reply. **Both bars are missed, on both models: the questions are refuted** and are not
adopted into lovell.

| Bar | Needed | Haiku, judged | Sonnet |
|-----|--------|---------------|--------|
| Original favoured | 30 of 40 | 23 (57%) | 20 (50%) |
| - `context` | 5 of 10 | 3 | 2 |
| - `conclusion` | 5 of 10 | 3 | 2 |
| - `shuffle` | 5 of 10 | 7 | 6 |
| - `merge` | 5 of 10 | 10 | 10 |
| Singles flagged | at most 6 of 60 | 41 (68%) | 24 (40%) |

- **Missing context or conclusion goes unnoticed.** On the 20 removals Haiku favoured the
  original in 6, the damaged text in 4 and neither in 10. It named a promise in all of its 420
  replies on the articles, also when the opening had been removed, and quoted a conclusion in 29
  of the 30 replies on texts that had lost theirs.
- **Text from another subject is always noticed**, 10 of 10 on both models.
- **Good paragraphs are flagged as often as before.** Haiku flags 68% of the singles;
  "the first sentence states the main point" flagged 64% in `CHECKLIST.md`. Most of it comes from
  `promise`, at 57%.
- "The longer text is better" wins 20 of the 40 pairs, as many as Sonnet.

**Reported, not judged.** On ParaReval Haiku favours one text in 47 of 80 pairs and agrees with
the annotator in 23 of those (49%), like a coin. Of the 8 texts the owner chose, Haiku favours 3
and ties on 3, and Sonnet favours 2 and ties on 2. Haiku flags 29 of the 40 damaged texts, but
also 20 of their 40 originals.

### Labels by hand

Ten singles flagged by Haiku, drawn by seed 0, read by the agent that ran the benchmark, a Claude
model:

| Label | Singles | Why |
|-------|---------|-----|
| Fair, 1 | `medical-agents` 31 | its last sentence starts a second analysis |
| Borderline, 3 | `hidden-signals` 2 and 26, `medical-agents` 32 | the subject shifts without a clear link, or two subjects share the paragraph |
| Unfair, 6 | `hidden-signals` 48 and 54, `byte-models` 15, `hallucination-incentives` 2 and 16, `medical-agents` 26 | see below |

Of the six unfair flags, two are methods paragraphs without a conclusion, and they do not need
one. In the other four Haiku takes the first sentence as a narrow promise and answers that it was
not delivered, although the paragraph develops it.

### What follows

The guides' definitions do not work as pass or fail questions to a model about one paragraph. A
single paragraph often leaves its context or its conclusion to its neighbours, so their absence
is not a fault that can be read from it alone.

One signal is left, found after the fact, so it is a lead and not a result: `promise` and
`connection` raised together. On Sonnet that marks all 10 merges and 5 of the 60 singles (8%); on
Haiku all 10 merges and 21 singles (35%). As with "one idea" in `CHECKLIST.md`, what a model sees
is a change of subject, and only the stronger model does so with few false alarms. Using it would
need its own preregistration, on new texts.

## Changes

**2026-12-23, before any model call.** The owner rated 9 of the 20 pairs and will not rate more.
The first version required him to choose a side in at least 13, and the questions to favour his
choice in at least 75% of those, with ties counted against them. With 8 that bar was already
inconclusive and the questions could not pass.

- His answers are recorded and reported, and no longer decide the verdict.
- Bar 3 now uses the published ratings of ParaReval, with a new sample, threshold and rule for
  ties. The threshold is lower, two thirds instead of 75%, because two people agree in about 78%
  of these pairs. Ties no longer count as disagreement, because nothing was planted in these
  pairs. Both changes make the bar easier to pass than the old one.
- Bars 1 and 2, the questions, the prompt, the pairs and the singles did not change.

**2026-12-23, second amendment, before any model call.** ParaReval is reported and no longer
judged, so the bar above was never used. The reason is the reading of 20 of its pairs, 17 of them
differing only in wording. The verdict rests on bars 1 and 2, which did not change, and it can no
longer say that people confirm the questions. In pair 11 a comma replaces a removed citation
number.

**2026-12-23, third amendment, after the pilot and before the full run.** The pilot projected
$6.43. Sonnet no longer reads ParaReval. That was a comparison that nothing is judged on, and the
cut rests on cost alone: no answer of the pilot had been read or scored, only its costs and its
count of unreadable replies. The bars and the calls that decide them did not change.
