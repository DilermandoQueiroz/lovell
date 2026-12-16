import pathlib
import re

LOCK = re.compile(r"^pylock(\.[^.]+)?\.toml$")


class OptionError(ValueError):
    pass


def split_group(value: str) -> tuple:
    if ":" in value:
        path, _, name = value.rpartition(":")
    else:
        path, name = "pyproject.toml", value
    if not name:
        raise OptionError("group name must not be empty")
    return path, name


def parse_group(value: str) -> tuple:
    path, name = split_group(value)
    filename = pathlib.PurePath(path).name
    local = "://" not in path
    if not local or (filename != "pyproject.toml" and not LOCK.match(filename)):
        raise OptionError("group paths use local 'pyproject.toml' or 'pylock.toml' files")
    return path, name.lower().replace("_", "-")


def parse_groups(values: list) -> list:
    seen = []
    for value in values:
        group = parse_group(value)
        if group not in seen:
            seen.append(group)
    return seen
