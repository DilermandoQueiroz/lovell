Add a `context_settings` argument to `Runner.invoke`. It is a mapping passed to the command's
context, and it takes precedence over the command's own `context_settings`. Unlike `**extra`, it
can hold a setting whose name is also a parameter of `invoke`, such as `color`:
`runner.invoke(cmd, [], context_settings={"color": True})` runs the command with color on, while
`invoke`'s own `color` argument keeps meaning whether the captured output keeps its styling.
