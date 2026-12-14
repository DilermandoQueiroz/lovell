# Roadmap

Milestones only. Each one is a GitHub issue that holds the details; this file holds the
order. An item is done when its issue closes. Everything ships `unmeasured` until the
benchmark runs; until then, the acceptance test is the evidence.

| # | Milestone | Ships | Release |
|---|-----------|-------|---------|
| 1 | First gates | `lovell check`: project checks, scope, diff budget, no added comments. Runs in lovell's own CI. | v0.1, shipped |
| 2 | [Adoption by agents](https://github.com/DilermandoQueiroz/lovell/issues/5) | `lovell init`: `lovell.toml` and the lovell block in `AGENTS.md`, for engineering and research. `llms.txt` and `SKILL.md`. | v0.2 |
| 3 | [Run records](https://github.com/DilermandoQueiroz/lovell/issues/6) | `lovell run -- <command>`: each experiment run leaves a record of its commit, clean tree, exit code and seed. | v0.2 |
| 4 | [Research gates](https://github.com/DilermandoQueiroz/lovell/issues/7) | `prereg`: predictions are committed before the first run. `claims`: every claim cites recorded, clean runs over at least 3 seeds. | v0.2 |
| 5 | [Red team](https://github.com/DilermandoQueiroz/lovell/issues/8) | `lovell review`: a second agent attacks the diff and the claims; recurring findings become gates. | v0.2 |
| 6 | [Acceptance](https://github.com/DilermandoQueiroz/lovell/issues/9) | A short paper with code, written by an agent under lovell in a new repository. Each correction becomes a gate or an issue. | v0.2 |
| 7 | [Figure contract](https://github.com/DilermandoQueiroz/lovell/issues/10) | The figure style module and its check from [`docs/research.md`](docs/research.md). | next |
| 8 | [Benchmark v0](https://github.com/DilermandoQueiroz/lovell/issues/11) | `lovell bench` with three tracks: engineering, swarm and autoresearch, plus a minimal harness as control. See [`bench/PLAN.md`](bench/PLAN.md). | later |
| 9 | [Lanes](https://github.com/DilermandoQueiroz/lovell/issues/12) | `plan`, `brief` and `report` files with their gates; the benchmark measures λ with and without them. | later |

Ideas that are not milestones yet live as GitHub issues labelled `idea`.
