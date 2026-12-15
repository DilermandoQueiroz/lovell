# Research track

**Status:** next, after the engineering benchmark.

Research has no test suite, so the stack builds the anchors that tests give engineering.
The principles carry over unchanged: strict contracts on what reaches the paper, freedom in
how the agent explores.

## Contracts

1. **One question per experiment.** Its README states the question, a measurable prediction
   and what would refute it, before the first real run. A result is never edited; a
   follow-up is a new experiment that cites it.
2. **Every number traces to a clean run.** A claim in the paper has an id, cites run ids
   from committed code over at least 3 seeds, and lives in an evidence ledger. Three is a floor,
   not a standard: single runs of the same method vary enough to flip conclusions
   ([Henderson et al. 2018, "Deep Reinforcement Learning that Matters"](https://arxiv.org/abs/1709.06560)),
   and few-run point estimates mislead
   ([Agarwal et al. 2021, "Deep Reinforcement Learning at the Edge of the Statistical Precipice"](https://arxiv.org/abs/2108.13264)).
   The floor is configurable with `seeds` and `unmeasured`; reporting intervals rather than
   counting seeds is the stronger target, left for future work.
3. **Two gates before a claim leaves `open`.** A deterministic one checks that every cited
   run exists, finished and came from clean code. A red-team review by a model other than
   the author looks for leakage, a metric that misses the claim, post-hoc selection and a
   moved prediction.
4. **Paid runs are preregistered**, with a priced pilot first.
5. **Citations come from a verified library.** A paper that is not in the reference
   manager is not cited.
6. **Figures follow a contract** (below), checked by code.
7. **Prose is judged, not dictated.** The agent drafts freely. An editor role applies the
   writing rubric after the draft, against the author's own example texts.

## Writing rubric

Nature-like: lead with the point, short sentences, precise terms, no filler, certainty
calibrated to the evidence. Results, interpretation and hypotheses are kept apart.

## Figure contract

One style module and one check, so figures stop being styled script by script.

| Rule | Nature target | ML venue target |
|------|---------------|-----------------|
| Width | 89 mm (single column) or 183 mm (double) | the venue's `\linewidth` |
| Text | 5–7 pt sans-serif, embedded fonts | 8–9 pt, embedded fonts |
| Panels | lowercase bold letters, a, b, c | the same |
| Colour | colour-blind-safe palette, meaning carried by more than hue | the same |
| Uncertainty | every estimate shows its interval and says what it is | the same |
| Provenance | every figure has a `<stem>.sources.json` naming its script and runs, checked by the `figures` gate (`unmeasured`) | the same |

The check fails a figure whose size, fonts or sources break the contract, with the fix in
its message.

## Open questions

- Which parts of the research loop to automate first: experiment loops in the style of
  autoresearch, or the claim ledger and its gates.
- Where Lean 4 pays in research code: invariants of an algorithm the paper relies on.
- How to benchmark it: reproduce known results, and red-team drafts with planted flaws
  (an unfair baseline, a citation that does not say what the text claims, an estimate with
  no interval).
