# Research formats

The files that `lovell run` and the `prereg`, `claims`, `citations`, `figures` and `knowledge` gates read
and write. They are plain files, committed with the code, so any agent can produce them by
hand. `unmeasured`

Paths and headings below are the defaults. A repository with its own layout changes them in
`lovell.toml`:

```toml
experiments = "expeditions"
prediction = ["Hypothesis and prediction"]
runs = "runs"
paper = "manuscript"
claims_manifest = "manuscript/claims.toml"
bibliography = "library.bib"
figures_dir = "manuscript/figures"
knowledge_dir = "knowledge"
```

`claims_manifest`, `bibliography` and `figures_dir` default to `claims.toml`, `references.bib` and
`figures` inside `paper`; `terms.toml` is always there. `runs` cannot hold `experiments` or `paper`,
since `lovell run` ignores uncommitted files under it. Set the layout before the first run: the
headings are part of the prediction's hash, so changing them later moves every prediction.
`unmeasured`

## Run records

`lovell run [--experiment NAME] [--seed N] -- <command>` writes one record per run at
`runs/<id>.json`. Records are committed. They are never rewritten.

```json
{
  "version": 2,
  "id": "20261214T210501Z-3f2a1c",
  "experiment": "cache-speedup",
  "command": "python experiments/cache-speedup/run.py",
  "seed": 0,
  "commit": "5ab1a98c0e7d…",
  "clean": true,
  "prediction": "9f86d081884c…",
  "exit_code": 0,
  "started": "2026-12-14T21:05:01Z",
  "seconds": 12.84,
  "metrics": {"speedup": 34.2}
}
```

| Field | Meaning |
|-------|---------|
| `version` | `2` for this format. Version `1` records, without `metrics`, still read as having none. |
| `id` | UTC start time as `YYYYMMDDTHHMMSSZ`, a dash and 6 random hex digits. The file name. |
| `experiment` | The experiment's directory name under `experiments/`, or `null`. |
| `command` | The command as one shell-quoted string. |
| `seed` | The integer passed as `LOVELL_SEED`, or `null` when no seed was given. |
| `commit` | The full hash of `HEAD` when the run started. |
| `clean` | `true` when nothing was uncommitted or untracked outside `runs/` when the run started. |
| `prediction` | The SHA-256 of the experiment's prediction at `commit`, or `null` when there is none. |
| `exit_code` | The command's exit code. |
| `started` | UTC start time, ISO 8601 with a `Z`. |
| `seconds` | Wall time of the command. |
| `metrics` | What the run measured: metric name to finite number, `{}` when the command wrote none. |

`lovell run` passes the command a path that does not exist yet as `LOVELL_METRICS`. The command
writes its results there as one JSON object of metric names to numbers. When the file is not
valid JSON or holds a value that is not a finite number, the record is still written, with
`metrics` empty, and `lovell run` exits 2: a run is never lost, and a claim cannot rest on it.

An experiment name matches `[A-Za-z0-9._-]+` and is not `.` or `..`.

## Experiments

Each experiment is a directory `experiments/<name>/` with a `README.md` that holds two
level-2 sections, each with text:

```markdown
## Prediction

Caching cuts median latency by at least 30% on the replay trace.

## Refuted if

The median improves by less than 10% over 3 seeds.
```

The prediction is the text of both sections: each section's body with trailing spaces
removed from every line and blank lines removed from both ends, joined as
`Prediction\n<body>\nRefuted if\n<body>`. Its SHA-256 is the record's `prediction`. With other
headings in `prediction`, the rule is the same over those headings, in the order listed; each
must be a level-2 section with text.

## Claims

`paper/claims.toml` lists the claims the paper makes:

```toml
[[claim]]
id = "cache-speedup"
text = "Caching cuts median latency by 34% (3 seeds)."
experiment = "cache-speedup"
runs = ["20261214T210501Z-3f2a1c", "20261214T211002Z-a81b07", "20261214T211533Z-0c44de"]
metric = "speedup"
value = 34
```

`metric` names a key of the runs' `metrics`, and `value` is the number the paper states: the
mean of that metric over the cited runs, rounded to the digits `value` is written with (`34`
to units, `34.0` to tenths).

A claim id matches `[A-Za-z0-9._-]+`. The paper is every `.md`, `.tex` and `.typ` file under
`paper/`; it cites a claim as `{claim:<id>}` or, in LaTeX, `\claim{<id>}`, an invisible marker
defined as `\newcommand{\claim}[1]{}`.

## Citations

`paper/references.bib` holds the paper's references in BibTeX. The `.tex` files under `paper/`
cite them with `\cite`, `\citep`, `\citet`, `\citealp`, `\citeauthor`, `\citeyear`,
`\parencite`, `\textcite`, `\autocite` or `\nocite`, starred or with optional `[...]`
arguments, one or more comma-separated keys. `\nocite{*}` cites nothing, and text after an
unescaped `%` is a comment. `unmeasured`

`lovell refs` looks up every cited entry online: one with a `doi` in Crossref, then in DataCite
when Crossref has no record; one with only an `eprint` (an arXiv id, optionally with `vN`) in
arXiv; and skips the rest. An arXiv DOI (`10.48550/`) goes straight to DataCite, which registers
it. A `doi` may be written as a `https://doi.org/` link. An entry fails when
no source has a record of it, or when its `title` or `year` disagrees. Titles are compared
ignoring case, braces, LaTeX commands, accents, punctuation and whitespace; the year only when
the entry has one. A network failure exits 2 and is never a finding. `unmeasured`

## Figures

Every figure under `paper/figures/` (`.pdf`, `.png`, `.svg`, `.jpg`, `.jpeg`, `.eps`, at any
depth) has a sidecar next to it with the same stem, `<stem>.sources.json`:

```json
{
  "script": "plots/latency.py",
  "runs": ["20261214T210501Z-3f2a1c", "20261214T211002Z-a81b07"],
  "experiment": "cache"
}
```

`script` is the repository-relative path of the script that draws the figure. `runs` lists
the run ids the figure plots. `experiment` is optional; when present, every run in `runs` is
a record of that experiment. Leave it out for a figure that compares experiments.
`unmeasured`

## Knowledge

`knowledge/` holds what a project has learned, as an
[Open Knowledge Format](https://github.com/open-knowledge-format/open-knowledge-format/blob/main/SPEC.md)
bundle (v0.3): one Markdown file per concept, with YAML frontmatter whose only required key
is `type`. `index.md` and `log.md` are reserved and need no frontmatter. Any OKF reader can
read the folder; lovell adds no key of its own. `unmeasured`

```markdown
---
type: finding
title: Caching halves median latency
sources:
  - id: run-a
    resource: ../runs/20261214T210501Z-3f2a1c.json
---

On the replay trace, caching cut median latency from 41 ms to 20 ms.[^run-a]
```

`type` is free. lovell reads one value: a `finding` states a result, so it cites the runs
behind it. A note that records a dead end or a decision chooses its own type and links its
evidence the same way. Paths follow OKF: a leading `/` starts at `knowledge/`, anything else
at the note's directory, so a run record is `../runs/<id>.json` from the top of the folder.

`knowledge/log.md` lists what happened, newest date first under `## YYYY-MM-DD` headings.
Entries are added, never rewritten.

The gate reads `type` and each `sources` entry's `resource` from the frontmatter in block
style, as above. A source written in flow style (`[{resource: …}]`) is not seen.

## Gates

All three are off by default and enabled in `lovell.toml` with `prereg = true`,
`claims = true` and `citations = true`.

A gate that is on and finds nothing to check says so, for these three and for `figures`,
`terms` and `knowledge` below: `unmeasured`

- It fails when its folder is missing or holds no files: `experiments/` for `prereg`,
  `knowledge/` for `knowledge`, `paper/` for the others. Git does not keep empty folders, so
  an empty one is missing in the next clone. `claims` alone does not fail when there are
  `experiments/` and no `paper/`: the experiments come first.
- When the folder has files but nothing to check yet, as after `lovell init --research`, the
  check passes and its `ok` line names the gate and the path it read.
- A change that turns such a gate off in `lovell.toml` passes, since the gate checked nothing.
  A path the base sets that does not exist gives way to the one the change sets.
- A `figures_dir` outside its default must exist, even when the paper does, and an
  `experiments` outside its default must hold an experiment: naming a folder says that yours
  are in it.

`prereg`, the prediction comes first:

- Every `experiments/<name>/` has a `README.md` with both sections.
- Every record of an experiment has a `prediction`.
- A record added in the change names a commit that exists, and the prediction at that
  commit matches the record's `prediction`.
- The experiment's current prediction matches the `prediction` of its first record, by
  `started`.

`claims`, every number traces to clean runs:

- `paper/claims.toml` parses, and claim ids are unique.
- Every `{claim:<id>}` and `\claim{<id>}` in the paper names a claim.
- Every run a claim cites has a record of the claim's experiment, with `clean` true and
  `exit_code` 0.
- Every claim cites at least `seeds` runs (default 3) with distinct, non-null seeds.
  `unmeasured`
- Every claim names a `metric` and a `value`, every run it cites recorded that metric, and
  the mean over those runs is within half a unit of the last digit written in `value`.

`citations`, every reference is in the library and resolvable: `unmeasured`

- When a key is cited, `paper/references.bib` exists and parses, with unique keys.
- Every cited key has an entry.
- Every cited entry has a non-empty `doi` or `eprint`.

`figures`, every figure traces to its script and runs, enabled with `figures = true`; a
paper without `paper/figures/` passes with a note:

- Every figure has a sidecar, and every sidecar has a figure.
- Every sidecar is valid JSON with exactly `script` and `runs`.
- `script` exists in the working tree.
- `runs` is not empty, and every run has a record with `clean` true and `exit_code` 0.

`terms`, the paper keeps one name per idea, enabled with `terms = true`. Measured by part A of
[`bench/readability/PLAN.md`](../bench/readability/PLAN.md), results in
[`bench/readability/results/`](../bench/readability/results/a.md). It reads
`paper/terms.toml`, which may be absent:

```toml
[[term]]
name = "tie block"
definition = "A maximal group of candidates with the same score."
avoid = ["tie group", "tied cluster"]
```

- No `.tex` file under `paper/` uses an `avoid` name, as a whole word in any case, outside
  comments, `\verb` and `verbatim` or `lstlisting` environments. One finding per name and file.

`knowledge`, every note is findable and traces to what it cites, enabled with
`knowledge = true`: `unmeasured`

- Every `.md` under `knowledge/`, except `index.md`, `log.md` and paths starting with `.`,
  starts with frontmatter that has a non-empty `type`.
- Every `sources` resource and every Markdown link without a URL scheme resolves to a file
  or directory inside the repository.
- Every run record a note cites or links has `clean` true and `exit_code` 0.
- A note of type `finding` cites at least one run record in `sources`.
- A `log.md` under `knowledge/` loses no line in the change.

Failures use the usual line, `path:line gate: cause → fix`.
