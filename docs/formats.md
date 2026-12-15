# Research formats

The files that `lovell run` and the `prereg`, `claims`, `citations` and `figures` gates read
and write. They are plain files, committed with the code, so any agent can produce them by
hand. `unmeasured`

## Run records

`lovell run [--experiment NAME] [--seed N] -- <command>` writes one record per run at
`runs/<id>.json`. Records are committed. They are never rewritten.

```json
{
  "version": 1,
  "id": "20261214T210501Z-3f2a1c",
  "experiment": "cache-speedup",
  "command": "python experiments/cache-speedup/run.py",
  "seed": 0,
  "commit": "5ab1a98c0e7d…",
  "clean": true,
  "prediction": "9f86d081884c…",
  "exit_code": 0,
  "started": "2026-12-14T21:05:01Z",
  "seconds": 12.84
}
```

| Field | Meaning |
|-------|---------|
| `version` | Always `1` for this format. |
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
`Prediction\n<body>\nRefuted if\n<body>`. Its SHA-256 is the record's `prediction`.

## Claims

`paper/claims.toml` lists the claims the paper makes:

```toml
[[claim]]
id = "cache-speedup"
text = "Caching cuts median latency by 34% (3 seeds)."
experiment = "cache-speedup"
runs = ["20261214T210501Z-3f2a1c", "20261214T211002Z-a81b07", "20261214T211533Z-0c44de"]
```

A claim id matches `[A-Za-z0-9._-]+`. The paper is every `.md`, `.tex` and `.typ` file under
`paper/`; it cites a claim as `{claim:<id>}` or, in LaTeX, `\claim{<id>}`, an invisible marker
defined as `\newcommand{\claim}[1]{}`.

## Citations

`paper/references.bib` holds the paper's references in BibTeX. The `.tex` files under `paper/`
cite them with `\cite`, `\citep`, `\citet`, `\citealp`, `\citeauthor`, `\citeyear`,
`\parencite`, `\textcite`, `\autocite` or `\nocite`, starred or with optional `[...]`
arguments, one or more comma-separated keys. `\nocite{*}` cites nothing, and text after an
unescaped `%` is a comment. `unmeasured`

`lovell refs` looks up every cited entry online: one with a `doi` in Crossref, one with only an
`eprint` (an arXiv id, optionally with `vN`) in arXiv, and skips the rest. A `doi` may be
written as a `https://doi.org/` link. An entry fails when
the source has no record of it, or when its `title` or `year` disagrees. Titles are compared
ignoring case, braces, LaTeX commands, accents, punctuation and whitespace; the year only when
the entry has one. A network failure exits 2 and is never a finding. `unmeasured`

## Figures

Every figure under `paper/figures/` (`.pdf`, `.png`, `.svg`, `.jpg`, `.jpeg`, `.eps`, at any
depth) has a sidecar next to it with the same stem, `<stem>.sources.json`:

```json
{
  "script": "plots/latency.py",
  "runs": ["20261214T210501Z-3f2a1c", "20261214T211002Z-a81b07"]
}
```

`script` is the repository-relative path of the script that draws the figure. `runs` lists
the run ids the figure plots. `unmeasured`

## Gates

All three are off by default and enabled in `lovell.toml` with `prereg = true`,
`claims = true` and `citations = true`. A repository without `experiments/` or `paper/`
passes them.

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

`citations`, every reference is in the library and resolvable: `unmeasured`

- When a key is cited, `paper/references.bib` exists and parses, with unique keys.
- Every cited key has an entry.
- Every cited entry has a non-empty `doi` or `eprint`.

`figures`, every figure traces to its script and runs, enabled with `figures = true`; a
repository without `paper/figures/` passes:

- Every figure has a sidecar, and every sidecar has a figure.
- Every sidecar is valid JSON with exactly `script` and `runs`.
- `script` exists in the working tree.
- `runs` is not empty, and every run has a record with `clean` true and `exit_code` 0.

Failures use the usual line, `path:line gate: cause → fix`.
