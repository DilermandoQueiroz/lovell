import ast
import io
import re
import tokenize
from collections import Counter
from collections.abc import Iterator

from lovell.config import Config
from lovell.diff import Diff, FileChange, GitError, git
from lovell.report import Finding

DIRECTIVES = ("noqa", "type:", "pragma", "fmt:", "pyright:", "mypy:", "ruff:", "pylint:")
ENCODING = re.compile(r"^[ \t\f]*#.*?coding[:=][ \t]*[-\w.]+", re.ASCII)
FIX = "delete it; let names and structure explain the code"


def exempt_comment(token: tokenize.TokenInfo, encoding_limit: int) -> bool:
    line, _ = token.start
    return (
        (line == 1 and token.line.startswith("#!"))
        or (line <= encoding_limit and ENCODING.match(token.line) is not None)
        or token.string[1:].lstrip().startswith(DIRECTIVES)
    )


def added_docstrings(tree: ast.Module, added: set[int]) -> Iterator[tuple[int, str]]:
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if ast.get_docstring(node, clean=False) is None:
            continue
        statement = node.body[0]
        if statement.end_lineno is not None:
            line = next(
                (n for n in range(statement.lineno, statement.end_lineno + 1) if n in added), None
            )
            if line is not None:
                yield line, "added docstring"


def base_comments(diff: Diff, change: FileChange) -> Counter[str]:
    source = change.old_path or change.path
    try:
        text = git(diff.root, "cat-file", "blob", f"{diff.base}:{source}")
        tokens = tokenize.generate_tokens(io.StringIO(text).readline)
        return Counter(token.string for token in tokens if token.type == tokenize.COMMENT)
    except (GitError, SyntaxError, tokenize.TokenError):
        return Counter()


def run(diff: Diff, config: Config) -> list[Finding]:
    if not config.comments:
        return []
    findings = []
    for change in diff.files:
        path = diff.root / change.path
        if not change.path.endswith(".py") or not change.added or path.is_symlink():
            continue
        try:
            with tokenize.open(path) as source:
                text = source.read()
            tree = ast.parse(text)
            tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
        except (OSError, SyntaxError, UnicodeError, tokenize.TokenError):
            continue
        added = {line for line, _ in change.added}
        first_line = text.partition("\n")[0].lstrip(" \t\f")
        encoding_limit = 2 if not first_line or first_line.startswith("#") else 1
        existing = base_comments(diff, change)
        comment_tokens = [token for token in tokens if token.type == tokenize.COMMENT]
        existing.subtract(token.string for token in comment_tokens if token.start[0] not in added)
        matches = []
        for token in comment_tokens:
            if token.start[0] not in added:
                continue
            if existing[token.string] > 0:
                existing[token.string] -= 1
            elif not exempt_comment(token, encoding_limit):
                matches.append((token.start[0], "added comment"))
        matches.extend(added_docstrings(tree, added))
        findings.extend(
            Finding("comments", cause, FIX, change.path, line) for line, cause in sorted(matches)
        )
    return findings
