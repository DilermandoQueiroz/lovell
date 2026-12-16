class Option:
    def __init__(self, name, envvar=None, show_envvar=False, default=None):
        self.name = name
        self.envvar = envvar
        self.show_envvar = show_envvar
        self.default = default

    def envvars(self, prefix=None) -> tuple:
        if isinstance(self.envvar, str):
            return (self.envvar,)
        if self.envvar:
            return tuple(self.envvar)
        return (f"{prefix}_{self.name.upper()}",) if prefix is not None else ()

    def error_hint(self) -> str:
        names = self.envvars() if self.show_envvar else ()
        quoted = ", ".join(f"'{name}'" for name in names)
        return f"'--{self.name}' (env var: {quoted})" if names else f"'--{self.name}'"

    def help_extra(self, prefix=None) -> str:
        if not self.show_envvar:
            return ""
        names = self.envvars(prefix)
        return "[env var: " + ", ".join(names) + "]" if names else ""

    def resolve(self, environ: dict, prefix=None):
        envvar = self.envvar
        if envvar is None and prefix is not None:
            envvar = f"{prefix}_{self.name.upper()}"
        names = () if envvar is None else (envvar,) if isinstance(envvar, str) else envvar
        for name in names:
            if environ.get(name):
                return environ[name]
        return self.default
