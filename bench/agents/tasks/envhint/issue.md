Options can read several environment variables, but their hints only handle one:

- `Option("token", envvar=["APP_TOKEN", "TOKEN"], show_envvar=True).error_hint()` gives
  `"'--token' (env var: '['APP_TOKEN', 'TOKEN']')"`; it should give
  `"'--token' (env var: 'APP_TOKEN', 'TOKEN')"`.
- `envvar=[]` shows `[env var: ]` in `help_extra()` and `(env var: '[]')` in the error hint. An
  empty list should behave like no environment variable at all, including the fallback to
  `PREFIX_NAME` when a prefix is given.
