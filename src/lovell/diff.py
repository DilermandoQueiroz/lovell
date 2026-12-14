import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

DEFAULT_BASES = ("origin/HEAD", "origin/main", "main", "origin/master", "master")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


class GitError(Exception):
    pass


@dataclass(frozen=True)
class FileChange:
    path: str
    added: tuple[tuple[int, str], ...] = ()
    removed: int = 0
    old_path: str | None = None


@dataclass(frozen=True)
class Diff:
    root: Path
    base: str
    files: tuple[FileChange, ...]


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-c", "core.quotePath=false", *args],
        cwd=root,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        raise GitError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def resolve_base(root: Path, base: str | None) -> str:
    candidates = (base,) if base else DEFAULT_BASES
    for candidate in candidates:
        try:
            return git(root, "merge-base", "HEAD", candidate).strip()
        except GitError:
            continue
    raise GitError(f"no merge base between HEAD and {' or '.join(candidates)}; pass --base REF")


def read(root: Path, base: str | None = None) -> Diff:
    merge_base = resolve_base(root, base)
    tracked = parse(git(root, "diff", "--no-color", "--no-ext-diff", "--unified=0", merge_base))
    untracked = git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
    files = tracked + [read_untracked(root, path) for path in untracked if path]
    return Diff(root=root, base=merge_base, files=tuple(files))


def read_untracked(root: Path, path: str) -> FileChange:
    data = (root / path).read_bytes()
    if b"\0" in data:
        return FileChange(path=path)
    lines = data.decode("utf-8", errors="replace").splitlines()
    return FileChange(path=path, added=tuple(enumerate(lines, start=1)))


def header_path(line: str) -> str | None:
    paths = line.removeprefix("diff --git ")
    length = (len(paths) - 5) // 2
    path = paths[2 : 2 + length]
    return path if paths == f"a/{path} b/{path}" else None


def parse(text: str) -> list[FileChange]:
    changes: list[FileChange] = []
    old_path = new_path = None
    added: list[tuple[int, str]] = []
    removed = 0
    line_number = 0
    in_hunk = False

    def flush() -> None:
        path = new_path or old_path
        moved_from = old_path if new_path and old_path != new_path else None
        if path:
            changes.append(
                FileChange(path=path, added=tuple(added), removed=removed, old_path=moved_from)
            )

    for line in text.splitlines():
        if line.startswith("diff --git "):
            flush()
            old_path = new_path = header_path(line)
            added, removed, in_hunk = [], 0, False
        elif not in_hunk and line.startswith("rename from "):
            old_path = line.removeprefix("rename from ")
        elif not in_hunk and line.startswith("rename to "):
            new_path = line.removeprefix("rename to ")
        elif not in_hunk and line.startswith("--- "):
            old_path = line[6:] if line.startswith("--- a/") else None
        elif not in_hunk and line.startswith("+++ "):
            new_path = line[6:] if line.startswith("+++ b/") else None
        elif match := HUNK.match(line):
            line_number = int(match.group(1))
            in_hunk = True
        elif in_hunk and line.startswith("+"):
            added.append((line_number, line[1:]))
            line_number += 1
        elif in_hunk and line.startswith("-"):
            removed += 1
    flush()
    return changes
