import os
import re
from pathlib import Path
from urllib.parse import unquote

from lovell import records
from lovell.config import Config
from lovell.diff import Diff
from lovell.report import Finding

RESERVED = {"index.md", "log.md"}
FENCE = re.compile(r"^\s*(```|~~~)")
TOP_KEY = re.compile(r"^([^\s:#][^:]*):(?:\s+(.*))?$")
RESOURCE = re.compile(r"^\s*(?:-\s+)?resource:\s*(.+?)\s*$")
INLINE_LINK = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+[\"'(][^)]*)?\)")
REFERENCE_LINK = re.compile(r"^\s{0,3}\[(?!\^)[^\]]+\]:\s*<?(\S+?)>?(?:\s|$)")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
FRONTMATTER = "start the file with ---, a line 'type: <kind>' and a closing ---"


def scalar(value: str) -> str:
    value = re.sub(r"\s+#.*$", "", value).strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def split(text: str) -> tuple[list[str] | None, int]:
    lines = text.split("\n")
    if not lines or lines[0].rstrip() != "---":
        return None, 0
    for index, line in enumerate(lines[1:], start=1):
        if line.rstrip() in ("---", "..."):
            return lines[1:index], index + 1
    return None, 0


def frontmatter(lines: list[str]) -> tuple[dict[str, str], list[tuple[int, str]]]:
    keys: dict[str, str] = {}
    resources: list[tuple[int, str]] = []
    current = None
    for number, line in enumerate(lines, start=2):
        if match := TOP_KEY.match(line):
            current = match.group(1).strip()
            keys[current] = scalar(match.group(2) or "")
        elif current == "sources" and (match := RESOURCE.match(line)):
            resources.append((number, scalar(match.group(1))))
    return keys, resources


def links(lines: list[str], first: int) -> list[tuple[int, str]]:
    found = []
    fenced = False
    for number, line in enumerate(lines, start=first):
        if FENCE.match(line):
            fenced = not fenced
            continue
        if fenced:
            continue
        found.extend((number, target) for target in INLINE_LINK.findall(line))
        found.extend((number, target) for target in REFERENCE_LINK.findall(line))
    return found


def resolve(root: Path, note: Path, target: str, config: Config) -> Path | None:
    path = unquote(target.split("#", 1)[0].split("?", 1)[0])
    if not path:
        return note
    start = root / config.knowledge_dir if path.startswith("/") else note.parent
    resolved = (start / path.lstrip("/")).resolve()
    return resolved if resolved.is_relative_to(root.resolve()) else None


def run_id(root: Path, path: Path, config: Config) -> str | None:
    runs = (root / config.runs).resolve()
    if path.parent != runs or path.suffix != ".json":
        return None
    return path.stem if records.ID_PATTERN.fullmatch(path.stem) else None


def check_run(root: Path, identifier: str, name: str, line: int, config: Config) -> list[Finding]:
    fix = "cite a clean, successful run"
    try:
        record = records.read(root, identifier, config.runs)
    except records.RecordError as error:
        return [Finding("knowledge", str(error), fix, name, line)]
    if not record.clean:
        return [Finding("knowledge", f"run {identifier} used a dirty worktree", fix, name, line)]
    if record.exit_code != 0:
        cause = f"run {identifier} failed with exit code {record.exit_code}"
        return [Finding("knowledge", cause, fix, name, line)]
    return []


def check_note(root: Path, note: Path, config: Config) -> list[Finding]:
    name = note.relative_to(root).as_posix()
    try:
        text = note.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return [Finding("knowledge", "note is unreadable", "save it as UTF-8 text", name, 1)]
    head, body_start = split(text)
    if head is None:
        return [Finding("knowledge", "note has no frontmatter", FRONTMATTER, name, 1)]
    keys, resources = frontmatter(head)
    if not keys.get("type"):
        return [Finding("knowledge", "note has no type", FRONTMATTER, name, 1)]
    findings = []
    cited_runs = []
    body = text.split("\n")[body_start:]
    targets = resources + links(body, body_start + 1)
    for line, target in targets:
        if SCHEME.match(target):
            continue
        path = resolve(root, note, target, config)
        if path is None or not path.exists():
            cause = f"'{target}' does not exist"
            fix = "link a file in the repository, relative to the note or from the knowledge root"
            findings.append(Finding("knowledge", cause, fix, name, line))
            continue
        if identifier := run_id(root, path, config):
            findings.extend(check_run(root, identifier, name, line, config))
            if (line, target) in resources:
                cited_runs.append(identifier)
    if keys["type"] == "finding" and not cited_runs:
        cause = "finding cites no run"
        runs = os.path.relpath(config.runs, config.knowledge_dir)
        fix = f"add a sources entry whose resource is {runs}/<run id>.json"
        findings.append(Finding("knowledge", cause, fix, name, 1))
    return findings


def check_logs(diff: Diff, config: Config) -> list[Finding]:
    findings = []
    for change in diff.files:
        path = Path(change.path)
        inside = path.is_relative_to(config.knowledge_dir)
        if inside and path.name == "log.md" and change.removed:
            cause = f"{change.removed} existing log line(s) changed or removed"
            fix = "restore them and add a new dated entry at the top instead"
            findings.append(Finding("knowledge", cause, fix, change.path, 1))
    return findings


def read_notes(root: Path, config: Config) -> list[Path]:
    directory = root / config.knowledge_dir
    return sorted(
        path
        for path in directory.rglob("*.md")
        if path.is_file()
        and path.name not in RESERVED
        and not any(part.startswith(".") for part in path.relative_to(directory).parts)
    )


def has_notes(root: Path, config: Config) -> bool:
    return bool(read_notes(root, config))


def run(diff: Diff, config: Config) -> list[Finding]:
    if not config.knowledge or not (diff.root / config.knowledge_dir).is_dir():
        return []
    notes = read_notes(diff.root, config)
    findings = [finding for note in notes for finding in check_note(diff.root, note, config)]
    return findings + check_logs(diff, config)
