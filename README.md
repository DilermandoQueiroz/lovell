![lovell: Out of contact, never off course.](https://raw.githubusercontent.com/DilermandoQueiroz/lovell/main/assets/cover.png)

# lovell

A research engineer stack for agents that ship fast. It aims at autonomous agents whose
code and research a human can trust without reviewing every line: out of contact, never
off course.

**Contracts, not choreography**: strict, executable gates on what lands; freedom in how the
agent gets there. Every part of lovell has to win its place in a benchmark, and lovell is
built under its own rules.

- [`MANIFESTO.md`](MANIFESTO.md): why this exists.
- [`PRINCIPLES.md`](PRINCIPLES.md): the rules, and the layer each one lives at.
- [`docs/design.md`](docs/design.md): what lovell ships, and why it stays light.
- [`ROADMAP.md`](ROADMAP.md): the milestones, in order.
- [`CONTRIBUTING.md`](CONTRIBUTING.md): how to contribute, as a person or an agent.
- [`AGENTS.md`](AGENTS.md): how an agent, in any harness, adopts lovell.
- [`bench/PLAN.md`](bench/PLAN.md): the benchmark, its layers and the order they run in.
- [`docs/research.md`](docs/research.md): the research track, next.

## Use

Add a `lovell.toml` at the root of the repository. Every key is optional. lovell reads it
from the base branch, so a change cannot loosen its own policy: a new policy takes effect
once it is merged. A repository without one on the base uses the working tree's to start.

```toml
check = "uv run pytest && uv run ruff check"
budget = 400
scope = ["src/", "tests/"]
comments = true
```

| Key | Gate |
|-----|------|
| `check` | The project's verification command passes. |
| `budget` | Added plus removed lines stay within the budget; lockfiles do not count. |
| `scope` | Every changed path sits under a listed directory (`src/`) or matches a pattern (`docs/*.md`). |
| `exclude` | Paths in the same form as `scope`, such as vendored code (`src/pkg/_vendor/`) or generated files (`*.graphql`), that `budget` and `comments` ignore. |
| `comments` | Added Python lines carry no comments or docstrings; tool directives such as `noqa` are allowed. A comment that rewords one it replaces line for line, or a docstring of the same definition with no more words, is an edit, not an addition. |
| `tests` | The change deletes no test file and no `test_` function, unless it renames or moves the test, or deletes the module the test imports. `unmeasured` |
| `prereg` | Every experiment's prediction was committed before its first run and has not moved since. |
| `claims` | Every claim the paper cites traces to at least `seeds` clean, successful recorded runs with distinct seeds, and its `value` is the mean of its `metric` over them. |
| `seeds` | The fewest distinct seeds a claim cites (default 3). `unmeasured` |
| `citations` | Every key a `.tex` file in `paper/` cites is in `paper/references.bib` with a `doi` or `eprint`. `unmeasured` |
| `figures` | Every figure under `paper/figures/` has a `.sources.json` naming its script and clean, successful runs, all from its `experiment` when it names one. `unmeasured` |
| `terms` | No `.tex` file in `paper/` uses a name `paper/terms.toml` lists under `avoid`. Measured in [`bench/readability/results/`](bench/readability/results/a.md). |
| `knowledge` | Every note under `knowledge/` is an [OKF](https://github.com/open-knowledge-format/open-knowledge-format) concept with a `type`, its in-repository links and sources resolve, a `finding` cites a clean, successful run, and `log.md` only gains entries. `unmeasured` |
| `reviewer` | The command `lovell review` sends its prompt to, such as `"claude -p"` or `"codex exec"`. |
| `review_max_lines` | `lovell review` refuses larger diffs (default 1000). |
| `lovell` | The lovell version to run, such as `"0.4"` (any 0.4.x) or `"0.4.0"`; another version exits 2, so an upgrade is a reviewed change to the pin. |

A repository that already has its own folders sets their paths; the defaults are what
`lovell init --research` writes. `run`, `review` and `refs` read them too. `unmeasured`

| Key | Default | Holds |
|-----|---------|-------|
| `experiments` | `"experiments"` | One directory per experiment. |
| `prediction` | `["Prediction", "Refuted if"]` | The README headings whose text is the prediction. |
| `runs` | `"runs"` | The run records. |
| `paper` | `"paper"` | The paper's files and its `terms.toml`. |
| `claims_manifest` | `claims.toml` in `paper` | The claims. |
| `bibliography` | `references.bib` in `paper` | The BibTeX library. |
| `figures_dir` | `figures` in `paper` | The figures and their sidecars. |
| `knowledge_dir` | `"knowledge"` | The notes. |

Paths are relative to the repository root. After changing one, run `uvx lovell init` to update
the block in `AGENTS.md`. While the base's path does not exist, lovell reads the one the change
sets, so the pull request that sets a path is already checked on it.

Then run it before opening a pull request:

```
uvx lovell check
```

It compares the working tree with the merge base, prints one line per failure as
`path:line gate: cause → fix`, or `lovell check: ok`, and exits 0 on success, 1 on a failed
gate and 2 on a configuration or git error. A research gate that is on and finds nothing to
check never passes in silence: it fails when its folder is missing or holds no files, and is
named on the `ok` line, with the path it read, when the folder has nothing to check yet
(`unmeasured`). `--json` prints the same result for machines, those gates under `notes`,
with an `error` field on exit 2. `--base REF` compares against another ref; in CI, pass the
pull request's target branch, and run the version the base pins, as the workflow `init` writes
does:

```
uvx --from 'lovell==0.4.*' lovell check --base origin/main
```

`uvx lovell init` adds lovell to a repository: a `lovell.toml` that pins the running version, the
lovell block in `AGENTS.md` (replaced, never duplicated, on a second run) and `CLAUDE.md` as `@AGENTS.md`.
`--research` also scaffolds `experiments/` and a LaTeX `paper/` for the research gates, and a
`lovell.toml` it creates turns on `prereg`, `claims`, `citations` and `figures`; an existing one
is left as it is. The block carries only the rules of the gates that are on, so `citations` alone
adds nothing about runs or claims (`unmeasured`); `init` tells you to add `check` when
`lovell.toml` has none. `check` reports a block in `AGENTS.md` that matches neither the base's
`lovell.toml` nor the one the change proposes.

To upgrade, raise `lovell` in `lovell.toml` and run `uvx lovell@latest init` in the same pull
request. The version the base pins checks that pull request and leaves the block to the new one,
which takes over once it is merged.

`uvx lovell calibrate [--last N] [--base REF]` replays the policy on the last N (default 30)
first-parent commits of the base branch, each against its first parent, and prints
`gate: K of N recent commits would fail` for each gate that fails, then `budget = P`, the
90th percentile of changed lines, and `scope = [...]`, the top-level paths touched. It skips
`check` and the research gates, always exits 0 and takes `--json`.

In a repository with its own conventions, `init` diagnoses and never overwrites. It suggests
`check` from the CI `run:` steps, `package.json`, a `Makefile` or `justfile` `test` target,
`tox.ini` or pytest; warns when `CLAUDE.md` does not import `AGENTS.md`; lists other agent
instruction files (`.cursorrules`, `.cursor/rules/`, `GEMINI.md`, ...); and writes
`.github/workflows/lovell.yml` only when no workflow mentions lovell. With `--research` it looks
for folders that already hold experiments, a paper, a `.bib` or figures under other names and
prints the key to set for each: the `.bib` a `.tex` file loads, the folder with the cited prose,
or every candidate when nothing tells them apart. It scaffolds only what the gates that are on
read and has no counterpart. It never sets the key for you: set it and run `init --research`
again, which also writes the paths into the block.

`uvx lovell run --experiment NAME --seed N -- <command>` runs an experiment and records the
run in `runs/<id>.json`: commit, clean tree, prediction, seed, exit code and time. The seed
reaches the command as `LOVELL_SEED`; the exit code is the command's. The command writes its
results as a JSON object to the path in `LOVELL_METRICS`, and the record keeps them as `metrics`.

`uvx lovell review` sends the diff, and `paper/claims.toml` when present, to the `reviewer`
command, a model other than the author, and prints its findings in the same format as
`check`. lovell holds no API key. The review exits 2 before the reviewer starts when that
manifest leads outside the repository or to a file git ignores. `unmeasured`

`uvx lovell refs` checks online that every reference the paper cites is real: an entry with a
`doi` must exist in Crossref or DataCite and one with an `eprint` in arXiv, with the title and
year the `.bib` gives. It prints findings in the same format as `check` and exits 2, not 1, when
the network fails. It is not part of `check`, which stays offline; run it in CI and before a pull
request. `unmeasured`

The research formats are in [`docs/formats.md`](docs/formats.md). Agents that read
[`llms.txt`](llms.txt) or load [`SKILL.md`](SKILL.md) get the full block, research rules included.

## Influences

- Lauren Tan, *All Code Is Slop (Except Mine)*: the trust pyramid, corrections turned into
  checks, no comments, formal verification with Lean 4 and TLA+.
- [Microsoft FreeHand](https://microsoft.github.io/FreeHand/): less prescribed process for
  capable models.
- [gstack](https://github.com/garrytan/gstack): adversarial review as red teaming.
- [autoresearch](https://github.com/karpathy/autoresearch),
  [AI Scientist](https://github.com/SakanaAI/AI-Scientist-v3) and
  [AI co-scientist](https://deepmind.google/blog/co-scientist-a-multi-agent-ai-partner-to-accelerate-research/):
  automated research loops.

Cover: *Earthrise*, Apollo 8, NASA.

## License

[Apache License 2.0](LICENSE).
