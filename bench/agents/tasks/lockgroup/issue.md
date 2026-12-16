`--group path:name` only reads dependency groups from `pyproject.toml`. Allow local lock files
too: `pylock.toml` and `pylock.<name>.toml` (for example `pylock.dev.toml`). A URL such as
`https://example.com/pylock.toml` is still refused, and so is any other file name. The error
for a refused path becomes `group paths use local 'pyproject.toml' or 'pylock.toml' files`.
