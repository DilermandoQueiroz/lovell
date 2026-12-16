import os


class UnsafeMemberError(ValueError):
    pass


def is_inside(directory: str, target: str) -> bool:
    directory = os.path.abspath(directory)
    target = os.path.abspath(target)
    return target == directory or target.startswith(os.path.join(directory, ""))


def check_members(destination: str, names: list) -> list:
    paths = []
    for name in names:
        path = os.path.join(destination, name)
        if not is_inside(destination, path):
            raise UnsafeMemberError(
                f"member {name!r} would be written outside {destination!r}"
            )
        paths.append(path)
    return paths


def common_prefix(names: list) -> str:
    parts = [name.split("/") for name in names if name]
    if not parts:
        return ""
    prefix = []
    for group in zip(*parts):
        if len(set(group)) != 1:
            break
        prefix.append(group[0])
    if all(len(part) == len(prefix) for part in parts):
        prefix = prefix[:-1]
    return "/".join(prefix)
