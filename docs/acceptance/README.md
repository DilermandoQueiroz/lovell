# Acceptance runs

Each run is one file, `NNN.md`, written while an agent produces a short paper with code under
lovell in a new repository ([issue #9](https://github.com/DilermandoQueiroz/lovell/issues/9)).
The log is the evidence for a release until the benchmark exists.

## Format

```markdown
# NNN: <the question>

- Repository: <url>
- Agent and model: <harness, model, effort>
- lovell: <version or commit>
- Prompt: "Use lovell to write a short paper with code on <the question>"
- Wall time: <hours>
- Tokens: <input / output, or cost>

## Interventions

### 1. <short title>

- When: <step of the work, commit or run id>
- What happened: <what the agent did>
- What the human said: <the correction, verbatim>
- Prevented by: <the gate or principle that would have caught it, or "nothing yet">
- Outcome: <gate added (PR), issue opened (#), or the reason it stays prose>

## Result

- `uvx lovell check`: <ok, or the failing lines>
- `uvx lovell review`: <findings and what was done with them>
- Claims that passed `prereg` and `claims`: <ids>
```

An intervention is any message from the human after the prompt. A run with none is the goal.
