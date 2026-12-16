import re

SUPPORTED = ("3.9", "3.10", "3.11", "3.12", "3.13", "3.14")
SPECIFIER = re.compile(r"^(~=|===|==|!=|<=|>=|<|>)\s*(\d+(?:\.\d+)*)(\.\*)?$")


class SpecifierError(ValueError):
    pass


def parse(text: str) -> list:
    specifiers = []
    for part in text.split(","):
        match = SPECIFIER.match(part.strip())
        if match is None:
            raise SpecifierError(f"invalid specifier: {part.strip()!r}")
        operator, version, wildcard = match.groups()
        numbers = tuple(int(number) for number in version.split("."))
        specifiers.append((operator, numbers, bool(wildcard)))
    return specifiers


def pad(version: tuple, length: int) -> tuple:
    return version + (0,) * (length - len(version))


def contains(specifier: tuple, candidate: tuple) -> bool:
    operator, version, wildcard = specifier
    if wildcard:
        same = candidate[: len(version)] == version
        return same if operator == "==" else not same
    length = max(len(version), len(candidate), 3)
    left, right = pad(candidate, length), pad(version, length)
    if operator == "~=":
        prefix = version[:-1]
        return left >= right and candidate[: len(prefix)] == prefix
    return {
        "==": left == right,
        "===": left == right,
        "!=": left != right,
        "<": left < right,
        "<=": left <= right,
        ">": left > right,
        ">=": left >= right,
    }[operator]


def minor_tuple(minor: str) -> tuple:
    return tuple(int(number) for number in minor.split("."))


def patches(minor: tuple, specifiers: list) -> set:
    found = {0, 10**6}
    for _, version, _ in specifiers:
        if version[:2] == minor and len(version) > 2:
            found.update(patch for patch in range(version[2] - 1, version[2] + 2) if patch >= 0)
    return found


def infer_targets(requires_python: str) -> list:
    specifiers = parse(requires_python)
    return [
        minor
        for minor in SUPPORTED
        if any(
            all(contains(specifier, minor_tuple(minor) + (patch,)) for specifier in specifiers)
            for patch in patches(minor_tuple(minor), specifiers)
        )
    ]
