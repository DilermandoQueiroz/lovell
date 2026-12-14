# Design

lovell is a thin layer of contracts around any coding agent. The agent works freely; lovell
acts only at the edges, before work lands.

## The four parts

| Part | What it does | Token cost |
|------|--------------|------------|
| Principles | A short block in the project's `AGENTS.md`: what must be true when work lands, never how to work. | Read once, under 1k tokens |
| Gates (`lovell check`) | Deterministic checks: the project's tests, added comments, the diff budget, and every rule the adopter promotes. Prints only failures, one line each, with the fix. | Zero to run; the agent reads only failures |
| Red team (`lovell review`) | A model other than the author attacks the diff, aimed at what gates cannot see. | The only part that spends a model, bounded by the diff |
| Benchmark (`lovell bench`) | Measures whether each part pays for itself, on public tasks and on the adopter's own repository. | Run on demand, with a budget |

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
5. **Agent-agnostic.** Plain files and shell commands.
6. **The project wins.** lovell never overrides a rule the project already has.
7. **Lightness is a gate.** lovell checks its own weight: the `AGENTS.md` block size, the
   time of `lovell check`, the review's tokens per 100 changed lines.

## Tools and memory

The harness owns both. lovell adds no tool: every part is a shell command, so an agent with
a single bash tool can use all of it. lovell's memory lives in files, never in the context
window: gates hold past corrections, git holds decisions, lane reports hold results. When a
harness compacts or prunes its context, nothing lovell needs is lost, because the gates run
again. `unmeasured`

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

Orchestrating agents, prescribing a process, or shipping a prompt library. Other tools move
the work; lovell decides what may land.
