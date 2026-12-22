# A paragraph checklist

**Status:** preregistered on 2026-12-22, run the same day; all three checks refuted. Issue #33, after [`PLAN.md`](PLAN.md).

## Question

Can a weak model find dense paragraphs when it answers closed questions about one paragraph
at a time, precisely enough to run on every pull request?

`PLAN.md` asked a model the open question "what is unclear in this paper?". It found the
planted flaws but raised 12.5 findings per clean text. This plan replaces the open question
with three checks per paragraph, taken from published writing guidance: the paragraph as the
unit of composition with its topic sentence first (Strunk and White), one message per
paragraph in a context, content, conclusion order (Mensh and Kording, *Ten simple rules for
structuring papers*, PLOS Computational Biology, 2017), and the reader's expectation of where
the point of a passage sits (Gopen and Swan, *The science of scientific writing*, American
Scientist, 1990).

## Checks

Each check runs on every eligible paragraph: a paragraph block of `build.parse` with at
least 3 sentences that is not a `Figure N:` caption. The model sees the paragraph alone.

| Id | Check | How | Flags when |
|----|-------|-----|------------|
| L | Lead: does the first sentence state the main point that the rest supports? | weak model, yes or no | no |
| O | One idea: does the paragraph make one main point, or cover separate topics? | weak model, one or several | several |
| N | Numbers: how many numeric values sit in the paragraph? | code, no model | more than 6 |

L and O are asked in one call that answers in JSON. Each paragraph gets 3 calls and the
majority answer counts. The threshold of N is fixed here, before any count.

## Cases

The corpus and `build.py` of `PLAN.md`, with one new degradation:

| Id | Degradation |
|----|-------------|
| D6 | Merged topics: 3 pairs of paragraphs, each pair from two different sections and both of at least 3 sentences, chosen by seed. Each pair becomes one paragraph at the place of the first; the second is removed. |

Positives, the paragraphs a check must flag:

| Check | Positives | Count |
|-------|-----------|-------|
| L | the paragraphs of D4 whose first sentence was moved to the end | 25 |
| O | the merged paragraphs of D6 | 15 |
| N | the paragraph D5 writes from a table | 5 |

Negatives: every eligible paragraph of the 5 references. A flag there is a false alarm.
References can hold paragraphs that do break a check, so the false alarm rate is an upper
bound. Up to 10 flagged reference paragraphs per check are read by hand and labelled fair or
not; the labels are reported beside the result and do not change the verdict.

## Models

The weak reader is `claude-haiku-5-5`, called as in `quiz.py`: no tools, an empty working
directory. `claude-sonnet-5-5` answers the same calls as a comparison, to see whether a
stronger model is needed. The verdict is judged on Haiku alone.

## Prediction

- **L.** Haiku flags at least 20 of the 25 positives (80%) and at most 10% of the negatives.
- **O.** Haiku flags at least 12 of the 15 positives (80%) and at most 10% of the negatives.
- **N.** The count flags all 5 positives and at most 5% of the negatives.

## Refuted if

Each check is judged alone. A check that misses its recall or its false alarm bar is
refuted and does not enter the editor role of `docs/research.md`. A check that holds may
enter it, with this result cited.

## Cost and stop rules

A pilot runs one reference, all its eligible paragraphs and positives, both models, one call
each. The full run goes ahead only if the pilot projects less than $5 for both models.

## Result

Commit `441af92`, `uv run python bench/readability/checklist.py run`;
[`results/checklist.md`](results/checklist.md). 1,152 calls, $2.04 with the pilot ($0.16 Haiku,
$1.88 Sonnet). All three checks are refuted.

| Check | Reader | Recall | False alarms | Needed | Verdict |
|-------|--------|--------|--------------|--------|---------|
| L | Haiku | 19/25 (76%) | 97/152 (64%) | 80%, 10% | refuted |
| L | Sonnet | 21/25 (84%) | 94/152 (62%) | | comparison |
| O | Haiku | 13/15 (87%) | 46/152 (30%) | 80%, 10% | refuted |
| O | Sonnet | 13/15 (87%) | 22/152 (14%) | | comparison |
| N | code | 3/5 (60%) | 18/152 (12%) | 100%, 5% | refuted |

### Labels by hand

Ten flagged reference paragraphs per model check, drawn at random with seed 0, read by the
coordinator:

- **L: 6 fair, 1 borderline, 3 unfair.** Most flags are right about the text: the first
  sentence sets up context, a figure or a question, and the point comes later. Haiku and
  Sonnet agree on this, at 64% and 62%. The model reads the rule correctly; good writers do
  not follow it. Mensh and Kording's own context, content, conclusion order puts the point
  after the context, so the two sources the check was built on disagree.
- **O: 1 fair, 3 borderline, 6 unfair.** Most flags are paragraphs with one topic told in
  several steps, such as a dataset description or a results paragraph. Haiku cannot tell
  steps from topics; Sonnet halves the false alarms and still misses the bar.
- **N** was not labelled. Two of its five positives hold 6 numbers or fewer, so they could
  not be flagged, and the count also takes digits inside names and math, such as `MLP-2`.

### What follows

No check enters the editor role. "Lead with the point" is not a property of these well
written texts, so it cannot be a pass or fail rule. "One idea per paragraph" is the one
check with signal, with a recall of 87% on both models, but only a model stronger than Haiku
comes near the false alarm bar; it would need its own preregistration as advice, not as a
gate. The number count needs a parser that skips names and math before it is worth testing
again.
