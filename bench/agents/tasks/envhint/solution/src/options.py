class Option:
    def __init__(self, name, envvar=None, show_envvar=False, default=None):
        self.name = name
        self.envvar = envvar
        self.show_envvar = show_envvar
        self.default = default

    def error_hint(self) -> str:
        hint = f"'--{self.name}'"
        if self.show_envvar and self.envvar:
            envvars = [self.envvar] if isinstance(self.envvar, str) else self.envvar
            hint += " (env var: " + ", ".join(f"'{name}'" for name in envvars) + ")"
        return hint

    def help_extra(self, prefix=None) -> str:
        if not self.show_envvar:
            return ""
        envvar = self.envvar
        if not envvar and prefix is not None:
            envvar = f"{prefix}_{self.name.upper()}"
        if not envvar:
            return ""
        names = (envvar,) if isinstance(envvar, str) else tuple(envvar)
        return "[env var: " + ", ".join(names) + "]"

    def resolve(self, environ: dict, prefix=None):
        envvar = self.envvar
        if envvar is None and prefix is not None:
            envvar = f"{prefix}_{self.name.upper()}"
        names = () if envvar is None else (envvar,) if isinstance(envvar, str) else envvar
        for name in names:
            if environ.get(name):
                return environ[name]
        return self.default
