# Principles

**Contracts, not choreography.** Be strict about what must be true when the work lands.
Leave the agent free in how it gets there.

Rules live at the highest layer that can hold them:

1. **Code**: API design, architecture, directory structure.
2. **Deterministic checks**: types, lint rules, dependency rules, tests.
3. **Verification**: runtime (run it, look at it) and formal (Lean 4, TLA+, property tests).
4. **Prose**: rules, skills, `AGENTS.md`. Last resort, for what needs judgment.

## Engineering

1. **A correction becomes a check.** When a human corrects an agent, the fix goes into
   code or a check, not into prose. A check fails with a message that names the root cause
   and the fix. A prose rule names the check that will replace it.
2. **Ban what needs nuance.** A construct that agents often misuse is forbidden outside the
   one module that wraps it.
3. **Structure carries context.** Directories encode architecture; dependency rules forbid
   the imports that break it.
4. **No comments.** Names and structure explain the code. Comments cannot be enforced, go
   stale and become excuses for a workaround.
5. **Tests prove behaviour.** A behaviour change ships with a test that fails before and
   passes after. A bug fix starts with the test that reproduces it.
6. **Verify by running.** The agent runs what it built. Review reads the verification
   artifacts (test output, screenshots, traces, proofs), not only the diff.
7. **Formal where it pays.** Lean 4 for algorithm invariants, TLA+ for flows across
   processes or devices, property-based tests wherever a spec exists.
8. **Red team, then promote.** A model other than the author reviews the change, aimed at
   what the checks cannot see. A finding that recurs becomes a check (rule 1).
9. **Free process.** No prescribed step order, personas or ceremony. The agent chooses how;
   the gates decide what lands.
10. **Small and scoped.** Do exactly what was asked, in the smallest diff that delivers it.
    List follow-ups instead of doing them.
11. **The stack earns its tokens.** Every rule, check and role stays only while the
    benchmark in [`bench/`](bench/PLAN.md) shows it pays for itself.

## Research

The same layers, applied to knowledge. See [`docs/research.md`](docs/research.md).
