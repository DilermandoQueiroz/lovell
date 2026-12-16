import re

PATTERN = re.compile(r"^(\d+(?:\.\d+)*)(?:(a|b|rc)(\d+))?(?:\.dev(\d+))?$")
PHASES = ("a", "b", "rc")


class Version:
    def __init__(self, release: tuple, pre=None, dev=None):
        self.release = tuple(release)
        self.pre = pre
        self.dev = dev

    @classmethod
    def parse(cls, text: str) -> "Version":
        match = PATTERN.match(text.strip())
        if match is None:
            raise ValueError(f"invalid version: {text!r}")
        release, phase, number, dev = match.groups()
        pre = (phase, int(number)) if phase else None
        return cls(
            tuple(int(part) for part in release.split(".")),
            pre,
            int(dev) if dev is not None else None,
        )

    def is_unstable(self) -> bool:
        return self.pre is not None or self.dev is not None

    def __str__(self) -> str:
        text = ".".join(str(part) for part in self.release)
        if self.pre is not None:
            text += f"{self.pre[0]}{self.pre[1]}"
        if self.dev is not None:
            text += f".dev{self.dev}"
        return text


def padded(release: tuple) -> tuple:
    return tuple(release) + (0,) * (3 - len(release))


def next_pre(pre: tuple, next_phase: bool) -> tuple:
    phase, number = pre
    if not next_phase:
        return phase, number + 1
    index = PHASES.index(phase)
    if index == len(PHASES) - 1:
        raise ValueError("rc is the last pre-release phase")
    return PHASES[index + 1], 0


def first_or_next_pre(version: Version, next_phase: bool) -> Version:
    if version.pre is None and version.dev is None:
        major, minor, patch = padded(version.release)[:3]
        return Version((major, minor, patch + 1), ("a", 0))
    pre = ("a", 0) if version.pre is None else next_pre(version.pre, next_phase)
    return Version(version.release, pre)


def bump(text: str, rule: str, next_phase: bool = False) -> str:
    version = Version.parse(text)
    major, minor, patch = padded(version.release)[:3]
    if rule == "major":
        new = Version((major + 1, 0, 0))
    elif rule == "minor":
        new = Version((major, minor + 1, 0))
    elif rule == "patch":
        new = Version((major, minor, patch + (0 if version.is_unstable() else 1)))
    elif rule == "prerelease":
        new = first_or_next_pre(version, next_phase)
    else:
        raise ValueError(f"unknown rule: {rule!r}")
    return str(new)
