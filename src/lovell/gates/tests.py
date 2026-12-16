import ast
from fnmatch import fnmatchcase
from pathlib import PurePosixPath

from lovell.config import Config
from lovell.diff import Diff, FileChange, GitError, git
from lovell.report import Finding

FIX = "restore it, or delete the code it tests in the same change"


def is_test_file(path: str) -> bool:
    pure = PurePosixPath(path)
    return (
        "tests" in pure.parts[:-1]
        or fnmatchcase(pure.name, "test_*.py")
        or fnmatchcase(pure.name, "*_test.py")
    )


def parse(path: str, text: str) -> ast.Module | None:
    if not path.endswith(".py"):
        return None
    try:
        return ast.parse(text)
    except (SyntaxError, ValueError):
        return None


def test_functions(tree: ast.Module | None) -> dict[str, int]:
    if tree is None:
        return {}
    found: dict[str, int] = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith(
            "test_"
        ):
            found.setdefault(node.name, node.lineno)
    return found


def imported_modules(tree: ast.Module | None) -> set[str]:
    if tree is None:
        return set()
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            modules.add(node.module)
            modules.update(f"{node.module}.{alias.name}" for alias in node.names)
    return modules


def module_names(path: str) -> set[str]:
    parts = list(PurePosixPath(path).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return {".".join(parts[start:]) for start in range(len(parts))}


def is_deleted(diff: Diff, change: FileChange) -> bool:
    return change.old_path is None and not (diff.root / change.path).exists()


def base_text(diff: Diff, change: FileChange) -> str | None:
    try:
        return git(diff.root, "cat-file", "blob", f"{diff.base}:{change.old_path or change.path}")
    except GitError:
        return None


def current_text(diff: Diff, change: FileChange) -> str:
    try:
        return (diff.root / change.path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def run(diff: Diff, config: Config) -> list[Finding]:
    if not config.tests:
        return []
    deleted_modules = {
        name
        for change in diff.files
        if change.path.endswith(".py") and is_deleted(diff, change)
        for name in module_names(change.path)
    }
    findings = []
    removed: dict[str, dict[str, int]] = {}
    added: dict[str, set[str]] = {}
    for change in diff.files:
        source = change.old_path or change.path
        if not (is_test_file(source) or is_test_file(change.path)):
            continue
        current = test_functions(parse(change.path, current_text(diff, change)))
        before = base_text(diff, change)
        tree = None if before is None else parse(source, before)
        original = test_functions(tree)
        added[change.path] = set(current) - set(original)
        if before is None or imported_modules(tree) & deleted_modules:
            continue
        removed[source] = {name: line for name, line in original.items() if name not in current}
        if not original and is_test_file(source) and is_deleted(diff, change):
            findings.append(Finding("tests", "deleted test file", FIX, source))
    for source, names in removed.items():
        elsewhere = set().union(*(found for path, found in added.items() if path != source))
        findings.extend(
            Finding("tests", f"deleted test '{name}'", FIX, source, line)
            for name, line in names.items()
            if name not in elsewhere
        )
    return findings
