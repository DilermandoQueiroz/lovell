from pathlib import PurePosixPath

from lovell.config import Config
from lovell.diff import Diff
from lovell.gates.scope import excluded
from lovell.report import Finding

LOCKFILES = frozenset(
    {
        "uv.lock",
        "poetry.lock",
        "Pipfile.lock",
        "package-lock.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "Cargo.lock",
        "go.sum",
        "Gemfile.lock",
        "composer.lock",
    }
)


def run(diff: Diff, config: Config) -> list[Finding]:
    if config.budget is None:
        return []
    changed = sum(
        len(change.added) + change.removed
        for change in diff.files
        if PurePosixPath(change.path).name not in LOCKFILES and not excluded(change.path, config)
    )
    if changed <= config.budget:
        return []
    return [
        Finding(
            gate="budget",
            cause=f"{changed} changed lines, budget {config.budget}",
            fix="split the change, or ship the smallest valuable slice and list follow-ups",
        )
    ]
