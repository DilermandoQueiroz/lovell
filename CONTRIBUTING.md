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

## Review with Codex

`uvx lovell review` sends your change to Codex. Codex can open files beyond the diff, and
what it opens goes to OpenAI. `-s read-only` stops it from writing, not from reading files
outside the repository. So `LOVELL_CODEX_PROFILE` must name a Codex profile that confines it
on your machine; while it is unset, the review stops before Codex starts.

This profile, in `~/.codex/lovell.config.toml`, lets Codex read the checkout and the system
files its commands need:

```toml
[permissions.lovell.filesystem]
":minimal" = "read"

[permissions.lovell.filesystem.":workspace_roots"]
"." = "read"
```

```
export LOVELL_CODEX_PROFILE=lovell
```

- The file and the `permissions` table must have the same name.
- If Codex is installed outside the system folders, add its folder to the first table, as
  `"/path/to/codex" = "read"`. Without it, Codex cannot run commands.
- Leave `sandbox_mode` out of your Codex configuration: Codex documents that it replaces the
  profile.
- The profile confines the commands Codex runs, not its MCP servers or connectors. Turn off
  those a review must not reach.
- Codex can still read ignored files inside the checkout. Keep secrets and private data out
  of it.
