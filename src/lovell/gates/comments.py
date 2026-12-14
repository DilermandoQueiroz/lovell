import ast
import io
import re
import tokenize
from collections.abc import Iterator

from lovell.config import Config
from lovell.diff import Diff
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


def run(diff: Diff, config: Config) -> list[Finding]:
    if not config.comments:
        return []
    findings = []
    for change in diff.files:
        if not change.path.endswith(".py") or not change.added:
            continue
        try:
            with tokenize.open(diff.root / change.path) as source:
                text = source.read()
            tree = ast.parse(text)
            tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
        except (OSError, SyntaxError, UnicodeError, tokenize.TokenError):
            continue
        added = {line for line, _ in change.added}
        first_line = text.partition("\n")[0].lstrip(" \t\f")
        encoding_limit = 2 if not first_line or first_line.startswith("#") else 1
        matches = [
            (token.start[0], "added comment")
            for token in tokens
            if token.type == tokenize.COMMENT
            and token.start[0] in added
            and not exempt_comment(token, encoding_limit)
        ]
        matches.extend(added_docstrings(tree, added))
        findings.extend(
            Finding("comments", cause, FIX, change.path, line) for line, cause in sorted(matches)
        )
    return findings
