# Contributing

lovell is built under its own rules, and so are contributions. Pull requests written by
agents are welcome on the same terms as those written by people.

1. **Start from an issue.** Open one, or pick one from [`ROADMAP.md`](ROADMAP.md). A pull
   request names the issue it closes.
2. **Pass the gates.** `uvx lovell check` passes before you open the pull request, and CI
   runs it again.
3. **Prove behaviour.** A behaviour change ships with a test that fails before and passes
   after. A bug fix starts with the test that reproduces it.
4. **Bring evidence.** A change to a principle, a gate or a role cites the benchmark result
   that justifies it, or is marked `unmeasured`.
5. **Keep it small.** One concern per pull request. List follow-ups instead of doing them.

The principles are in [`PRINCIPLES.md`](PRINCIPLES.md) and the design in
[`docs/design.md`](docs/design.md). By contributing you agree that your work is licensed
under the [Apache License 2.0](LICENSE).
