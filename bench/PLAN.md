# Benchmark

![lovell over time: layer A flaws caught against layer B friction](evolution.svg)

Add a point with `uv run python bench/record.py --label <version>`. When cases change, score
every version again on them with `uv run python bench/record.py --rescore`, which installs
each point's commit, so the line compares versions on the same cases. Redraw with
`uv run python bench/plot.py`.

Every part of lovell has to win its place here. A part that measures no better than its
absence is deleted or loosened; a flaw that no part catches becomes the next gate.

## Layers and domains

The benchmark is a pyramid: many cheap, deterministic measurements at the bottom, a few
costly end-to-end ones at the top. Each layer runs in both of lovell's domains.

| Layer | Question | Software | Research | Cost |
|-------|----------|----------|----------|------|
| A. Gates | Does each gate catch the flaw it promises, and only that? | Planted violations and evasions of `check`, `budget`, `scope`, `comments` | Planted flaws in predictions, runs, claims, citations and figures | Offline, free |
| B. Friction | How often would lovell block work that was fine? | `lovell check` over merged pull requests of public repositories | Left to the personal level | Offline, free |
| C. Red team | Does `lovell review` find what gates cannot, without false alarms? | Planted bugs and decoys ([`engineering.md`](engineering.md)), errors outside the diff ([`review/PLAN.md`](review/PLAN.md)) | Leakage, unfair baselines, cherry-picked seeds, and decoys | One model call per case |
| D. Overhead | What does lovell cost an agent, and does it get stuck? | Trivial coding tasks with and without lovell | A trivial experiment from prediction to claim | Small agent runs |
| E. Outcome | Do agents under lovell produce better work per token? | Resolved issues ([`engineering.md`](engineering.md)) | Claims that hold when re-run with new seeds | Full agent runs |
| F. Scale | Do lanes raise λ? | Swarms on one codebase | Swarms on an autoresearch loop | Many agent runs |
| G. Personal | All of the above on the adopter's own repository | Tasks mined from its history | Flaws planted in its experiments | Varies |

Ablations, each part on and off, are a mode of layers C to E, not a layer of their own. They
decide what stays.

## Tiers

| Tier | Software | Research | Plan |
|------|----------|----------|------|
| 1 | A, B | A | [`gates/PLAN.md`](gates/PLAN.md), [`friction/PLAN.md`](friction/PLAN.md) |
| 2 | C, D | C, D | [`review/PLAN.md`](review/PLAN.md) for a first part of C, [`agents/PLAN.md`](agents/PLAN.md) for the D pilot |
| 3 | E | E | [`engineering.md`](engineering.md) for software |
| 4 | F, G | F, G | not written |

A tier starts when the one below it has run, so each result shapes the next: a gap found in
A becomes a gate before E measures lovell, and a gate that only adds friction in B leaves
before any tokens are spent on it.

Readable papers (#33) are measured across layers A to E without human readers, in
[`readability/PLAN.md`](readability/PLAN.md).

## Rules

1. Each layer is preregistered in its own `PLAN.md`: question, cases, prediction and what
   refutes it, fixed before the first run. Later changes are logged in that file.
2. Every paid run has a priced pilot first and stop rules.
3. Decoys and a `bare` control arm sit in every layer that has them.
4. Results cite the commit and the command that produced them.
