import os
import re
import subprocess
from dataclasses import dataclass
from itertools import islice
from pathlib import Path

DEFAULT_BASES = ("origin/HEAD", "origin/main", "main", "origin/master", "master")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
PINNED_SETTINGS = (
    "core.quotePath=false",
    "diff.noprefix=false",
    "diff.mnemonicPrefix=false",
    "diff.relative=false",
    "diff.renames=true",
    "diff.ignoreSubmodules=none",
)
DIFF_OPTIONS = (
    "--patch-with-raw",
    "-z",
    "--unified=0",
    "--no-color",
    "--no-ext-diff",
    "--no-textconv",
    "--find-renames",
    "--ignore-submodules=none",
)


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
    pinned = [option for setting in PINNED_SETTINGS for option in ("-c", setting)]
    result = subprocess.run(
        ["git", *pinned, *args],
        cwd=root,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        raise GitError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def has_commits(root: Path) -> bool:
    try:
        git(root, "rev-parse", "--verify", "--quiet", "HEAD")
    except GitError:
        return False
    return True


def resolve_base(root: Path, base: str | None) -> str:
    if not has_commits(root):
        empty_tree = git(root, "hash-object", "-t", "tree", os.devnull).strip()
        if base in (None, empty_tree):
            return empty_tree
    candidates = (base,) if base else DEFAULT_BASES
    for candidate in candidates:
        try:
            return git(root, "merge-base", "HEAD", candidate).strip()
        except GitError:
            continue
    raise GitError(f"no merge base between HEAD and {' or '.join(candidates)}; pass --base REF")


def read(root: Path, base: str | None = None) -> Diff:
    merge_base = resolve_base(root, base)
    tracked = parse(git(root, "diff", *DIFF_OPTIONS, merge_base))
    untracked = git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
    files = tracked + [read_untracked(root, path) for path in untracked if path]
    return Diff(root=root, base=merge_base, files=tuple(files))


def between(root: Path, base: str, head: str) -> Diff:
    files = parse(git(root, "diff", *DIFF_OPTIONS, base, head))
    return Diff(root=root, base=base, files=tuple(files))


def lines_of(text: str) -> list[str]:
    lines = text.split("\n")
    return lines[:-1] if lines[-1] == "" else lines


def read_untracked(root: Path, path: str) -> FileChange:
    full_path = root / path
    if full_path.is_symlink() or not full_path.is_file():
        return FileChange(path=path)
    data = full_path.read_bytes()
    if b"\0" in data:
        return FileChange(path=path)
    lines = lines_of(data.decode("utf-8", errors="replace"))
    return FileChange(path=path, added=tuple(enumerate(lines, start=1)))


def parse_inventory(raw: str) -> list[tuple[str, str | None, int]]:
    fields = raw.split("\0")
    entries = []
    position = 0
    while position < len(fields) and fields[position].startswith(":"):
        status = fields[position].split()[-1]
        if status[0] == "R":
            entries.append((fields[position + 2], fields[position + 1], 1))
            position += 3
        elif status[0] == "C":
            entries.append((fields[position + 2], None, 1))
            position += 3
        else:
            entries.append((fields[position + 1], None, 2 if status[0] == "T" else 1))
            position += 2
    return entries


def parse_patch(section: list[str]) -> tuple[tuple[tuple[int, str], ...], int]:
    added = []
    removed = 0
    line_number = 0
    in_hunk = False
    for line in section:
        if match := HUNK.match(line):
            line_number = int(match.group(1))
            in_hunk = True
        elif in_hunk and line.startswith("+"):
            added.append((line_number, line[1:]))
            line_number += 1
        elif in_hunk and line.startswith("-"):
            removed += 1
    return tuple(added), removed


def split_sections(patch: str) -> list[list[str]]:
    sections: list[list[str]] = []
    for line in lines_of(patch):
        if line.startswith("diff --git ") or not sections:
            sections.append([])
        sections[-1].append(line)
    return sections


def parse(output: str) -> list[FileChange]:
    if not output:
        return []
    raw, _, patch = output.partition("\0\0")
    inventory = parse_inventory(raw + "\0")
    sections = split_sections(patch)
    expected = sum(patches for _, _, patches in inventory)
    if len(sections) != expected:
        raise GitError(f"git diff gave {len(sections)} patches where {expected} were expected")
    remaining = iter(sections)
    changes = []
    for path, old_path, patches in inventory:
        parsed = [parse_patch(section) for section in islice(remaining, patches)]
        added = tuple(line for lines, _ in parsed for line in lines)
        removed = sum(count for _, count in parsed)
        changes.append(FileChange(path=path, added=added, removed=removed, old_path=old_path))
    return changes
