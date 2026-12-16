import ast
import difflib
import io
import re
import tokenize
from collections import Counter
from collections.abc import Iterator

from lovell.config import Config
from lovell.diff import Diff, FileChange, GitError, git
from lovell.gates.scope import excluded
from lovell.report import Finding

DIRECTIVES = ("noqa", "type:", "pragma", "fmt:", "pyright:", "mypy:", "ruff:", "pylint:")
ENCODING = re.compile(r"^[ \t\f]*#.*?coding[:=][ \t]*[-\w.]+", re.ASCII)
DEFINITIONS = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
FIX = "delete it; let names and structure explain the code"


def exempt_comment(token: tokenize.TokenInfo, encoding_limit: int) -> bool:
    line, _ = token.start
    return (
        (line == 1 and token.line.startswith("#!"))
        or (line <= encoding_limit and ENCODING.match(token.line) is not None)
        or token.string[1:].lstrip().startswith(DIRECTIVES)
    )


def docstrings(
    node: ast.AST, path: tuple[str, ...] = ()
) -> Iterator[tuple[tuple[str, ...], ast.stmt, str]]:
    if isinstance(node, (ast.Module, *DEFINITIONS)):
        text = ast.get_docstring(node, clean=False)
        if text is not None:
            yield path, node.body[0], text
    for child in ast.iter_child_nodes(node):
        name = (child.name,) if isinstance(child, DEFINITIONS) else ()
        yield from docstrings(child, (*path, *name))


def added_docstrings(
    tree: ast.Module, added: set[int], previous: dict[tuple[str, ...], str]
) -> Iterator[tuple[int, str]]:
    for path, statement, text in docstrings(tree):
        if statement.end_lineno is None:
            continue
        line = next(
            (n for n in range(statement.lineno, statement.end_lineno + 1) if n in added), None
        )
        if line is None:
            continue
        if path in previous and len(text.split()) <= len(previous[path].split()):
            continue
        yield line, "added docstring"


def encoding_limit(text: str) -> int:
    first_line = text.partition("\n")[0].lstrip(" \t\f")
    return 2 if not first_line or first_line.startswith("#") else 1


def base_text(diff: Diff, change: FileChange) -> str:
    source = change.old_path or change.path
    try:
        return git(diff.root, "cat-file", "blob", f"{diff.base}:{source}")
    except GitError:
        return ""


def comment_tokens(text: str) -> list[tokenize.TokenInfo]:
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (SyntaxError, tokenize.TokenError):
        return []
    return [token for token in tokens if token.type == tokenize.COMMENT]


def base_docstrings(text: str) -> dict[tuple[str, ...], str]:
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return {}
    return {path: docstring for path, _, docstring in docstrings(tree)}


def replaced_comments(old_text: str, new_text: str) -> Counter[range]:
    limit = encoding_limit(old_text)
    old_lines = [
        token.start[0] for token in comment_tokens(old_text) if not exempt_comment(token, limit)
    ]
    matcher = difflib.SequenceMatcher(
        None, old_text.splitlines(), new_text.splitlines(), autojunk=False
    )
    return Counter(
        {
            range(j1 + 1, j2 + 1): sum(i1 < line <= i2 for line in old_lines)
            for tag, i1, i2, j1, j2 in matcher.get_opcodes()
            if tag == "replace"
        }
    )


def run(diff: Diff, config: Config) -> list[Finding]:
    if not config.comments:
        return []
    findings = []
    for change in diff.files:
        path = diff.root / change.path
        if not change.path.endswith(".py") or not change.added or path.is_symlink():
            continue
        if excluded(change.path, config):
            continue
        try:
            with tokenize.open(path) as source:
                text = source.read()
            tree = ast.parse(text)
            tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
        except (OSError, SyntaxError, UnicodeError, tokenize.TokenError):
            continue
        added = {line for line, _ in change.added}
        limit = encoding_limit(text)
        old_text = base_text(diff, change)
        existing = Counter(token.string for token in comment_tokens(old_text))
        replaceable = replaced_comments(old_text, text)
        comments = [token for token in tokens if token.type == tokenize.COMMENT]
        existing.subtract(token.string for token in comments if token.start[0] not in added)
        matches = []
        for token in comments:
            line = token.start[0]
            if line not in added:
                continue
            block = next((lines for lines in replaceable if line in lines), range(0))
            if existing[token.string] > 0:
                existing[token.string] -= 1
                replaceable[block] -= 1
            elif exempt_comment(token, limit):
                continue
            elif replaceable[block] > 0:
                replaceable[block] -= 1
            else:
                matches.append((line, "added comment"))
        matches.extend(added_docstrings(tree, added, base_docstrings(old_text)))
        findings.extend(
            Finding("comments", cause, FIX, change.path, line) for line, cause in sorted(matches)
        )
    return findings
