A `pyproject.toml` whose `tool` key is not a table, for example `tool = "none"`, crashes
`read_settings` with `AttributeError: 'str' object has no attribute 'get'`, and makes
`find_project_root` crash too while it walks up the directories. `read_settings` should raise
`ConfigError("tool must be a table")`, as it already does for a non-table `[tool.fmt]`, and
`find_project_root` should simply not treat that directory as configured for fmt.
