import os


class SettingsError(Exception):
    pass


def boolean(value: str) -> bool:
    return value.strip().lower() in ("1", "true", "yes", "on")


DEFAULTS = {"max-workers": 4, "timeout": 15, "parallel": True, "cache-dir": "~/.cache/app"}
NORMALIZERS = {"max-workers": int, "timeout": int, "parallel": boolean}


def variable(key: str) -> str:
    return "APP_" + key.upper().replace("-", "_")


class Settings:
    def __init__(self, values=None, environ=None):
        self.values = dict(values or {})
        self.environ = os.environ if environ is None else environ

    def get(self, key: str):
        if key not in DEFAULTS:
            raise SettingsError(f"unknown setting {key!r}")
        raw = self.environ.get(variable(key))
        if raw is not None:
            normalize = NORMALIZERS.get(key, str)
            if normalize is int and not raw.strip().lstrip("+-").isdigit():
                raise SettingsError(
                    f"Invalid value for environment variable {variable(key)}: {raw!r}"
                )
            return normalize(raw)
        return self.values.get(key, DEFAULTS[key])
