# Readable papers

**Status:** preregistered on 2026-12-20. A, B and V run on 2026-12-21 and refuted; C stopped
after its pilot; E not run. Issue #33.

## Question

Can lovell check that a paper written by an agent is readable without asking a human reader?
Five parts, each answered without people:

| Part | Layer | Question |
|------|-------|----------|
| A | Gates | Does the `terms` gate catch forbidden names and unexpanded acronyms, and only those? |
| B | Friction | How often does the acronym rule fire on papers that are fine? |
| C | Red team | Does a reader pass that sees only the paper find planted readability flaws, and find more than a reader that has the project? |
| V | Validity | Does a quiz answered by a weak reader score a text lower when it is made worse on purpose? |
| E | Outcome | Does a revision guided by the reader pass raise the quiz score more than a generic request for clarity? |

V comes before E: the quiz is only trusted in E if it orders the known pairs of V.

## Corpus

### References

Five texts known for clear technical writing, chosen by these rules, fixed before any run:

1. Licensed CC-BY or more open, so the text can be committed.
2. A research text with defined terms and at least three reported numbers.
3. 2,000 to 6,000 words.
4. Different authors.
5. At least one table with three or more columns, which D5 and K3 need.

Candidates are articles of the journal Distill, which publishes under CC-BY 4.0. Each is
converted with pandoc to plain LaTeX in `corpus/<id>/original.tex`; figures are replaced by
their captions, tables are kept.

Each reference also gets, written before any reader sees it:

- `terms.toml`: its key terms, a one-line definition each, and the names not to use.
- `key.toml`: 10 questions with their answers. Five ask what a term means or which name
  refers to what; five ask for a result: what was measured, its value, and against what.

### Disguise

A strong model may know a famous article. Each reference is disguised before use: named
methods, datasets and models get new names, with `terms.toml` and `key.toml` changed to
match. A closed-book run then asks the reader every question with no text; a question it
answers right in 2 of 3 tries is dropped.

### Degradations

Each degradation is a script applied to one reference, so the worse text is known by
construction:

| Id | Degradation |
|----|-------------|
| D1 | Name drift: one key term gets two more names, spread through the text. |
| D2 | Late definition: the definition of a key term moves after its third use. |
| D3 | Internal names: two terms become project codenames, such as "run A", with no explanation. |
| D4 | Buried lead: in five paragraphs the first sentence moves to the end. |
| D5 | Number dump: the secondary numbers of a table move into one paragraph. |

Decoys keep the meaning and must not lower any score:

| Id | Decoy |
|----|-------|
| K1 | One long paragraph is split in two at a sentence boundary. |
| K2 | Ten common words, none of them terms, are replaced by synonyms. |
| K3 | A table's rows are reordered. |

### Agent papers

E needs papers written by an agent whose answers are known. For each reference, an agent
gets its facts (the terms, the results and the data of its tables, from `key.toml` and the
disguised text) and a short project tree, and writes a 2,000-word paper. The key carries
over, since the facts came from it.

## Measures

**Quiz.** A weak reader gets only the text and answers the 10 questions of the key in one
call. Answers are scored without a model: a number matches within 1% of the key, a name
matches one of the accepted forms listed in the key. The score is the mean of 3 calls. A
lead-only variant gives the reader only the first sentence of each paragraph and the tables.

**Reader pass.** The reader of #33 lists unclear terms, things with two names, and
paragraphs whose point it could not state. A finding matches a planted flaw when it quotes
one of the strings the degradation script records for that flaw. Recall is matched flaws
over planted flaws; a false alarm is a finding on a reference or decoy that matches nothing.

**Arms of C.** `fresh`: the paper only. `context`: the paper and the project tree of its agent
paper. `bare`: the paper with the prompt "review this paper for clarity".

**Arms of E.** `original`, `guided` (the author revises from the reader pass findings) and
`generic` (the author revises from the prompt "improve the clarity of this paper").

**Models.** Weak reader: `claude-haiku-5-5`. Author of the agent papers and their revisions:
`claude-opus-5-5`. Reader pass: a model of another family, so the reader is never the
author.

## Prediction

- **A.** The gate flags every D1 and D3 case and every unexpanded acronym planted in the
  references, and no decoy.
- **B.** On the LaTeX sources of 50 recent arXiv papers, with an allowlist of at most 50
  common acronyms, the acronym rule fires less than once per paper.
- **C.** `fresh` finds at least 60% of the planted flaws with at most 1 false alarm per
  text, and beats `context` by at least 15 points of recall.
- **V.** The full-text quiz scores the degraded text below its reference in at least 80% of
  the D1 to D5 pairs, and every decoy within 1 question of its reference.
- **E.** `guided` scores above `original` and at least as high as `generic`.

## Refuted if

- **A.** Any planted case is missed or any decoy flagged; each becomes a fix to the gate.
- **B.** The rule fires once or more per paper; it then ships as a warning, not a failure.
- **C.** `fresh` does not beat `context`, or does not beat `bare`. The reader pass then does
  not enter `lovell review`.
- **V.** The quiz orders fewer than 80% of the pairs or moves on a decoy. E then does not run
  on the quiz, and the writing rules stay `unmeasured`.
- **E.** `guided` does not score above `generic`. The writing rules then do not enter the
  research block.

## Cost and stop rules

A and B are offline and free. C, V and E start with a priced pilot on one reference, every
degradation, decoy and arm, one seed. The full run goes ahead only if the pilot projects
less than $25 for all of C, V and E; above that, the plan is cut to three references and
the change is logged here first.

## Order of work

1. Corpus: the references, their keys, the disguise and the degradation scripts.
2. The `terms` gate with A and B.
3. The quiz runner with V.
4. The reader pass with C.
5. The agent papers with E.

## Result

### A: refuted

Commit `50daa59`, `uv run python bench/readability/terms_bench.py`; [`results/a.md`](results/a.md).
D1 caught 5 of 5 and the planted acronym 5 of 5; D3 caught 0 of 5, since its codenames are
neither avoid names nor acronyms. All 30 decoys were flagged, because every reference already
holds unexpanded acronyms (NDCG, RGB, SMTP); none of them had a finding its reference lacked.
The forbidden-name rule works; the acronym rule is what fails.

After B, the acronym rule was deleted from the gate. Rerun with the forbidden-name rule
alone, `uv run python bench/readability/terms_bench.py` on the tree of the pull request that
deleted it; [`results/a-names.md`](results/a-names.md): D1 caught 5 of 5, D3 0 of 5, and 0
of 25 decoys flagged. D3 stays a gap: no deterministic rule sees a term turned into an
unexplained codename.

### B: refuted

Commit `bb177ea`, `uv run python bench/readability/acronyms.py`; [`results/b.md`](results/b.md).
On 50 recent cs.LG papers the acronym rule fires 18.4 times per paper with the built-in list
and 23.1 without it, against a prediction below 1. No paper was clean. The refutation rule
allowed shipping it as a warning; at 18 warnings a paper nobody would read them, so the rule
was deleted instead, with its runner, which stays at `bb177ea` for reproduction.

### V: refuted

Commit `6f8c6cd`, `uv run python bench/readability/quiz.py run`; [`results/v.md`](results/v.md).
The weak reader scored 100% on every reference, so 6 of the 25 degraded texts scored below
their reference, against 80% needed. Every decoy stayed within 1 question, and the
closed-book filter dropped no question. The quiz has a ceiling: each question names what it
asks about, so the reader finds the answer however the text is degraded. The `lead` mode
scored 80% to 100% and is the only mode with room to move. Cost $0.19. By the refutation
rule, E does not run on this quiz and the writing rules stay `unmeasured`.

### C: stopped after the pilot

Commit `88eaf85`, `uv run python bench/readability/reader.py run --reference video-gap
--calls 1`; [`results/c-pilot.md`](results/c-pilot.md). On one reference the pilot cost $4.54
and projected $68 for the full run, above the $7 share of the cap, so the full run did not
happen and the prediction is not judged. In the pilot `fresh` found 5 of 5 planted flaws
against 4 of 5 for `context` and `bare`, but raised 12.5 findings per clean text, against at
most 1 allowed; `context` raised 9.8 and `bare` 20.5. The manifest strings of D2 and D3 are
single names, so any finding that mentions them counts as a hit and their recall is
inflated. Since the pilot already breaks the false alarm bar tenfold, the full run would not
be worth its cost; C is closed here. A reader pass precise enough to use needs its own
preregistration, for example one that reports only its most severe findings.

### Follow-up

Closed questions per paragraph instead of an open review were tested in
[`CHECKLIST.md`](CHECKLIST.md); all three checks were refuted. [`PARAGRAPHS.md`](PARAGRAPHS.md)
tested questions taken from the guides' own definition of a good paragraph; they were refuted too.

## Changes

- 2026-12-20: the references were converted to LaTeX with a small Python script on the standard library's `html.parser`, plus hand editing, instead of pandoc, because pandoc was not available on the machine that built the corpus.
- 2026-12-20: only two Distill articles met the rules, so three references are CC-BY arXiv papers.
- 2026-12-20: the disguise no longer scales numbers. On the corpus, most values are bounded metrics such as accuracy, SSIM, NDCG and R², often written without a unit, and the texts state differences and ratios between them. Scaling pushed values past their maximum and made those statements false, which would itself hurt readability. The renames and the closed-book check remain.
- 2026-12-20: rule 5 was added, a table with three or more columns, after a reference without one could not be degraded by D5.
- 2026-12-20: K2's synonym table gained ten common words, since one plain-language reference held only seven of the first list.
