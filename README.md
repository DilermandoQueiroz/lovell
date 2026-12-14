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
- [`bench/PLAN.md`](bench/PLAN.md): the preregistered engineering benchmark.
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
| `comments` | Added Python lines carry no comments or docstrings; tool directives such as `noqa` are allowed. |

Then run it before opening a pull request:

```
uvx lovell check
```

It compares the working tree with the merge base, prints one line per failure as
`path:line gate: cause → fix`, or `lovell check: ok`, and exits 0 on success, 1 on a failed
gate and 2 on a configuration or git error. `--json` prints the same result for machines,
with an `error` field on exit 2. `--base REF` compares against another ref; in CI, pass the
pull request's target branch.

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
