from fnmatch import fnmatchcase

from lovell.config import Config
from lovell.diff import Diff
from lovell.report import Finding


def in_scope(path: str, entry: str) -> bool:
    if entry.endswith("/"):
        return path.startswith(entry)
    return fnmatchcase(path, entry)


def run(diff: Diff, config: Config) -> list[Finding]:
    if not config.scope:
        return []
    return [
        Finding(
            gate="scope",
            cause="changed outside the scope",
            fix="revert it, or add it to scope in lovell.toml",
            path=change.path,
        )
        for change in diff.files
        if not any(in_scope(change.path, entry) for entry in config.scope)
    ]
