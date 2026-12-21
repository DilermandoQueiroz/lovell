import re
import subprocess
import tomllib
from dataclasses import dataclass, fields
from importlib.metadata import version
from pathlib import Path

FILENAME = "lovell.toml"


class ConfigError(Exception):
    pass


class PinError(ConfigError):
    pass


@dataclass(frozen=True)
class Config:
    check: str | None = None
    budget: int | None = None
    scope: tuple[str, ...] = ()
    exclude: tuple[str, ...] = ()
    comments: bool = False
    tests: bool = False
    prereg: bool = False
    claims: bool = False
    citations: bool = False
    seeds: int = 3
    figures: bool = False
    terms: bool = False
    knowledge: bool = False
    reviewer: str | None = None
    review_max_lines: int = 1000
    lovell: str | None = None


EXPECTED_TYPES = {
    "check": str,
    "budget": int,
    "scope": list,
    "exclude": list,
    "comments": bool,
    "tests": bool,
    "prereg": bool,
    "claims": bool,
    "citations": bool,
    "seeds": int,
    "figures": bool,
    "terms": bool,
    "knowledge": bool,
    "reviewer": str,
    "review_max_lines": int,
    "lovell": str,
}


def running_version() -> str:
    return version("lovell")


def check_pin(pin: object) -> None:
    if not isinstance(pin, str) or not re.fullmatch(r"\d+(\.\d+)*", pin):
        raise ConfigError(f"{FILENAME}: 'lovell' must be a version such as \"0.3\"")
    running = running_version()
    if running.split(".")[: pin.count(".") + 1] != pin.split("."):
        raise PinError(
            f"{FILENAME}: pins lovell {pin}, running {running}"
            f" → run uvx --from 'lovell=={pin}.*' lovell check, or raise the pin"
        )


def read_policy(root: Path, base: str) -> bytes | None:
    committed = subprocess.run(
        ["git", "cat-file", "blob", f"{base}:{FILENAME}"], cwd=root, capture_output=True
    )
    if committed.returncode == 0:
        return committed.stdout
    path = root / FILENAME
    if not path.exists():
        return None
    try:
        return path.read_bytes()
    except OSError as error:
        raise ConfigError(f"{FILENAME}: {error.strerror}") from error


def load(root: Path, base: str) -> Config:
    data = read_policy(root, base)
    return Config() if data is None else parse(data)


def parse(raw: bytes) -> Config:
    try:
        data = tomllib.loads(raw.decode("utf-8"))
    except UnicodeDecodeError as error:
        raise ConfigError(f"{FILENAME}: not valid UTF-8") from error
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{FILENAME}: {error}") from error
    if "lovell" in data:
        check_pin(data["lovell"])
    known = {field.name for field in fields(Config)}
    for key, value in data.items():
        if key not in known:
            raise ConfigError(f"{FILENAME}: unknown key '{key}', expected one of {sorted(known)}")
        expected = EXPECTED_TYPES[key]
        if type(value) is not expected:
            raise ConfigError(f"{FILENAME}: '{key}' must be a {expected.__name__}")
    if not all(isinstance(item, str) for item in data.get("scope", [])):
        raise ConfigError(f"{FILENAME}: 'scope' must be a list of paths")
    if not all(isinstance(item, str) for item in data.get("exclude", [])):
        raise ConfigError(f"{FILENAME}: 'exclude' must be a list of paths")
    if data.get("budget", 1) < 1:
        raise ConfigError(f"{FILENAME}: 'budget' must be a positive number of lines")
    if data.get("seeds", 1) < 1:
        raise ConfigError(f"{FILENAME}: 'seeds' must be a positive number of seeds")
    if data.get("review_max_lines", 1) < 1:
        raise ConfigError(f"{FILENAME}: 'review_max_lines' must be a positive number of lines")
    data["scope"] = tuple(data.get("scope", ()))
    data["exclude"] = tuple(data.get("exclude", ()))
    return Config(**data)
