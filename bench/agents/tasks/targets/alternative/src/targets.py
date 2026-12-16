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


def strip(specifier: tuple) -> list:
    operator, version, wildcard = specifier
    if wildcard:
        return [specifier]
    if operator == "!=":
        return []
    if operator == "~=" and len(version) > 2:
        return [(">=", version[:2], False), ("==", version[:2], True)]
    if operator in ("~=", "==", ">=", "===", ">"):
        return [(">=" if operator == ">" else operator, version[:2], False)]
    return [specifier]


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


def infer_targets(requires_python: str) -> list:
    specifiers = [stripped for specifier in parse(requires_python) for stripped in strip(specifier)]
    return [
        minor
        for minor in SUPPORTED
        if all(contains(specifier, minor_tuple(minor)) for specifier in specifiers)
    ]
