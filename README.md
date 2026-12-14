# stack

A research engineer stack for coding agents. It aims at fast, autonomous agents whose
code and research a human can trust without reviewing every line.

**Contracts, not choreography**: strict, executable gates on what lands; freedom in how the
agent gets there. Every part of the stack has to win its place in a benchmark.

- [`PRINCIPLES.md`](PRINCIPLES.md): the rules, and the layer each one lives at.
- [`AGENTS.md`](AGENTS.md): how an agent, in any harness, adopts the stack.
- [`bench/PLAN.md`](bench/PLAN.md): the preregistered engineering benchmark.
- [`docs/research.md`](docs/research.md): the research track, next.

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
