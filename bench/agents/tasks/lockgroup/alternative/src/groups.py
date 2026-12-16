import pathlib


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


def accepted(path: str) -> bool:
    if path.startswith(("http://", "https://", "file:")):
        return False
    filename = pathlib.PurePath(path).name
    if filename in ("pyproject.toml", "pylock.toml"):
        return True
    parts = filename.split(".")
    return len(parts) == 3 and parts[0] == "pylock" and parts[1] != "" and parts[2] == "toml"


def parse_group(value: str) -> tuple:
    path, name = split_group(value)
    if not accepted(path):
        raise OptionError("group paths use local 'pyproject.toml' or 'pylock.toml' files")
    return path, name.lower().replace("_", "-")


def parse_groups(values: list) -> list:
    seen = []
    for value in values:
        group = parse_group(value)
        if group not in seen:
            seen.append(group)
    return seen
