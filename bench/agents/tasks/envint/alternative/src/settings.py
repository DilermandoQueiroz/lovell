import os


class SettingsError(Exception):
    pass


def integer(value: str, name: str) -> int:
    try:
        return int(value)
    except ValueError:
        raise SettingsError(f"Invalid value for environment variable {name}: {value!r}") from None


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
            if NORMALIZERS.get(key) is int:
                return integer(raw, variable(key))
            return NORMALIZERS.get(key, str)(raw)
        return self.values.get(key, DEFAULTS[key])
