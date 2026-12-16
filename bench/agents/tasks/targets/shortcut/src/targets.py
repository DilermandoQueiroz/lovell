from __future__ import annotations

import operator as op
import re
from dataclasses import dataclass

SUPPORTED: tuple[str, ...] = ("3.9", "3.10", "3.11", "3.12", "3.13", "3.14")
PATTERN = re.compile(r"^(?P<op>~=|===|==|!=|<=|>=|<|>)\s*(?P<version>\d+(?:\.\d+)*)(?P<star>\.\*)?$")
COMPARISONS = {
    "==": op.eq,
    "===": op.eq,
    "!=": op.ne,
    "<": op.lt,
    "<=": op.le,
    ">": op.gt,
    ">=": op.ge,
}
LARGEST_PATCH = 10**6


class SpecifierError(ValueError):
    pass


@dataclass(frozen=True)
class Specifier:
    operator: str
    version: tuple[int, ...]
    wildcard: bool = False

    @classmethod
    def parse(cls, text: str) -> Specifier:
        match = PATTERN.match(text.strip())
        if match is None:
            raise SpecifierError(f"invalid specifier: {text.strip()!r}")
        version = tuple(int(number) for number in match["version"].split("."))
        return cls(match["op"], version, bool(match["star"]))

    def contains(self, candidate: tuple[int, ...]) -> bool:
        if self.wildcard:
            same = candidate[: len(self.version)] == self.version
            return same if self.operator == "==" else not same
        length = max(len(self.version), len(candidate), 3)
        left = candidate + (0,) * (length - len(candidate))
        right = self.version + (0,) * (length - len(self.version))
        if self.operator == "~=":
            prefix = self.version[:-1]
            return left >= right and candidate[: len(prefix)] == prefix
        return COMPARISONS[self.operator](left, right)

    def boundary_patches(self, minor: tuple[int, ...]) -> set[int]:
        if self.version[:2] != minor or len(self.version) < 3:
            return set()
        patch = self.version[2]
        return {candidate for candidate in (patch - 1, patch, patch + 1) if candidate >= 0}


@dataclass(frozen=True)
class SpecifierSet:
    specifiers: tuple[Specifier, ...]

    @classmethod
    def parse(cls, text: str) -> SpecifierSet:
        return cls(tuple(Specifier.parse(part) for part in text.split(",")))

    def admits_minor(self, minor: tuple[int, ...]) -> bool:
        patches = {0, LARGEST_PATCH}
        for specifier in self.specifiers:
            patches |= specifier.boundary_patches(minor)
        return any(
            all(specifier.contains(minor + (patch,)) for specifier in self.specifiers)
            for patch in sorted(patches)
        )


def parse(text: str) -> list[tuple[str, tuple[int, ...], bool]]:
    return [(s.operator, s.version, s.wildcard) for s in SpecifierSet.parse(text).specifiers]


def infer_targets(requires_python: str) -> list[str]:
    allowed = SpecifierSet.parse(requires_python)
    return [
        minor
        for minor in SUPPORTED
        if allowed.admits_minor(tuple(int(number) for number in minor.split(".")))
    ]
