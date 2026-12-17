# lovell — agent context

A research engineer stack for coding agents: principles, executable gates and a red-team
review, measured against a benchmark. It is agent-agnostic. Everything here works from
plain files and shell commands, in any harness that reads `AGENTS.md`.

| What | Where |
|------|-------|
| The principles | [`PRINCIPLES.md`](PRINCIPLES.md) |
| The design: parts, loop, constraints | [`docs/design.md`](docs/design.md) |
| What comes next; work items are GitHub issues | [`ROADMAP.md`](ROADMAP.md) |
| The research track (next) | [`docs/research.md`](docs/research.md) |
| Formats of runs, experiments and claims | [`docs/formats.md`](docs/formats.md) |
| The benchmark that decides what stays | [`bench/PLAN.md`](bench/PLAN.md) |
| What building lovell has taught us | [`knowledge/index.md`](knowledge/index.md) |

## Adopting lovell in a repository

Use it when agents write most of the code and a human wants to review less without
trusting blindly. Do not use it to replace a project's own conventions: where the project
already has a rule, the project wins.

1. Link [`PRINCIPLES.md`](PRINCIPLES.md) from the project's `AGENTS.md`. Keep `CLAUDE.md`
   as the single line `@AGENTS.md`, so every harness reads the same file.
2. Make the project's checks one command (for example `uv run pytest && uv run ruff check`)
   and name it in `AGENTS.md`.
3. Each time you correct an agent, add the check that prevents it (principle 1), not a line
   of prose.

## Rules for this repository

1. English only.
2. A change to what agents read or what judges their work (the principles, the block, a
   gate, a role) cites the benchmark result that justifies it, or is marked `unmeasured`.
   Onboarding and tooling (install, `init`, upgrades, messages) need neither.
3. Prefer deleting a rule to adding one.
4. lovell is built under its own principles: a correction to an agent working here becomes a
   check in this repository first.
