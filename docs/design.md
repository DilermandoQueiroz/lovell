# Design

lovell is **thin control over thick state, with strict edges**. The agent works freely, what
the work needs to survive lives in committed files, and lovell acts only at the edges,
before work lands.

## Three ideas

| Idea | What it means | Where it lives |
|------|---------------|----------------|
| Thin control | Say what must be true when work lands, never how to work: no step order, persona, role or router. | The principles, under 1k tokens |
| Thick state | Everything a long task needs after a reset is a committed file with one update mode: append-only, frozen or mutable. | The [state](#state) below |
| Strict edges | Deterministic gates and a red team decide what lands; the benchmark decides which of them stay. | `lovell check`, `lovell review`, `lovell bench` |

Thin control follows [FreeHand](https://microsoft.github.io/FreeHand/): capable models do
better, and spend less, when the harness stops prescribing how they work. Thick state
follows [AiScientist](https://arxiv.org/abs/2604.13018): on long ML engineering tasks,
removing its shared file workspace cost 6.4 points on PaperBench and 31.8 points of medal
rate on MLE-Bench Lite, mostly in the later rounds of diagnosis and improvement. lovell
takes the workspace and leaves the roles. Where AiScientist keeps its files by convention
between personas, lovell makes the rules of its state checkable. `unmeasured`

## The four parts

| Part | What it does | Token cost |
|------|--------------|------------|
| Principles | A short block in the project's `AGENTS.md`: what must be true when work lands, never how to work. | Read once, under 1k tokens |
| Gates (`lovell check`) | Deterministic checks: the project's tests, added comments, the diff budget, and every rule the adopter promotes. Prints only failures, one line each, with the fix. | Zero to run; the agent reads only failures |
| Red team (`lovell review`) | A model other than the author attacks the diff, aimed at what gates cannot see. | The only part that spends a model, bounded by the diff |
| Benchmark (`lovell bench`) | Measures whether each part pays for itself, on public tasks and on the adopter's own repository. | Run on demand, with a budget |

## State

The harness owns the context window; lovell owns nothing in it. Each file below holds one
kind of state, changes in one way and is checked by a gate, so an agent that loses its
context reads the files again and the gates still hold.

| File | Holds | Mode | Checked by |
|------|-------|------|------------|
| `AGENTS.md` block | what must be true when work lands | mutable, by humans | its size, in lovell's own tests |
| `lovell.toml` | the policy | mutable, read from the base commit | CI: a change cannot loosen its own policy |
| gates | past corrections | grow by promotion | their tests |
| git history | decisions and their diffs | append-only | git |
| `experiments/<name>/README.md` | the question, the prediction, what refutes it | frozen at the first run | `prereg` |
| `runs/<id>.json` | what each run measured, from which commit | append-only | `lovell run`, `claims` |
| `paper/claims.toml`, figure sidecars | what the paper states, traced to runs | mutable | `claims`, `figures` |
| `knowledge/` | what the project has learned: findings, decisions, dead ends, as [OKF](https://github.com/open-knowledge-format/open-knowledge-format) notes | notes mutable, `log.md` append-only | `knowledge` |
| lane `plan`, `brief`, `report` | who may touch what, and what came back | one per lane | `unmeasured` |

[`formats.md`](formats.md) specifies the research and knowledge files.

## The loop

```
agent works freely → lovell check → lovell review → pull request
                          ↑                │
                          └── a finding that recurs becomes a gate
```

A correction to an agent, or a review finding that recurs, becomes a deterministic gate.
Over time the red team has less to find, cost falls and trust rises.

## Constraints

1. **Outside the agent loop.** No router, persona or required hook. lovell runs before a
   pull request and in CI, never at every step.
2. **Context budget.** Everything an agent must read fits in under 1k tokens. Anything else
   loads on demand.
3. **Minimal output.** Failures only, as `file:line cause → fix`, with `--json` for machines.
   Success is one line.
4. **No install weight.** One Python package on the standard library and git, run with
   `uvx lovell`. lovell's own overhead stays under one second.
5. **Agent-agnostic.** Plain files and shell commands. lovell adds no tool: an agent with a
   single bash tool can use all of it.
6. **The project wins.** lovell never overrides a rule the project already has.
7. **Lightness is a gate.** lovell checks its own weight: the `AGENTS.md` block size, the
   time of `lovell check`, the review's tokens per 100 changed lines.

## Lanes

lovell does not run swarms; orchestrators do. When several agents work at once, lovell
gives them a contract in three files:

| File | Written by | Holds |
|------|------------|-------|
| `plan` | the human or lead agent | the lanes, their paths, budget and preregistered success test |
| `brief` | the lead, one per lane | the goal, the paths the lane may touch, the budget |
| `report` | the lane agent | what changed, the evidence, the tokens spent, the decisions left for a human |

Gates enforce the contract: a lane touches only its paths, lanes do not overlap, shared
files are append-only, the budget holds, the success test was written before the work and
the report has its fields. `unmeasured`

Swarms scale sublinearly: N agents finish in about the time of one divided by N^λ, with
λ between roughly 0.5 and 0.7 ([Ord](https://www.tobyord.com/writing/swarm-scaling)).
Whether lovell's lanes raise λ is a benchmark question, not a claim.

## Not in scope

Orchestrating agents, assigning personas or roles, prescribing a process, or shipping a
prompt library. Other tools move the work; lovell decides what may land.
