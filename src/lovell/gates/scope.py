from fnmatch import fnmatchcase

from lovell.config import Config
from lovell.diff import Diff
from lovell.report import Finding


def in_scope(path: str, entry: str) -> bool:
    if entry.endswith("/"):
        return path.startswith(entry)
    return fnmatchcase(path, entry)


def excluded(path: str, config: Config) -> bool:
    return any(in_scope(path, entry) for entry in config.exclude)


def run(diff: Diff, config: Config) -> list[Finding]:
    if not config.scope:
        return []
    return [
        Finding(
            gate="scope",
            cause="changed outside the scope",
            fix="revert it, or add it to scope in lovell.toml",
            path=path,
        )
        for change in diff.files
        for path in (change.old_path, change.path)
        if path is not None and not any(in_scope(path, entry) for entry in config.scope)
    ]
