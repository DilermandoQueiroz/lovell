import re
import tomllib
from pathlib import Path, PurePosixPath

from lovell.config import Config
from lovell.diff import Diff
from lovell.report import Finding

TERMS = "terms.toml"
VERBATIM = re.compile(r"\\begin\{(verbatim\*?|lstlisting)\}.*?\\end\{\1\}", re.DOTALL)
VERB = re.compile(r"\\verb\*?([^\sa-zA-Z*]).*?\1")
COMMENT = re.compile(r"(?<!\\)%[^\n]*")


def blank(text: str, pattern: re.Pattern) -> str:
    return pattern.sub(lambda match: re.sub(r"[^\n]", " ", match.group(0)), text)


def prose(text: str) -> str:
    return blank(blank(blank(text, VERBATIM), VERB), COMMENT)


def line_of(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def forbidden(path: str, text: str, terms: list[dict]) -> list[Finding]:
    findings = []
    for term in terms:
        for name in term.get("avoid", []):
            words = r"\s+".join(re.escape(part) for part in name.split())
            match = re.search(rf"(?<![\w-]){words}(?![\w-])", text, re.IGNORECASE)
            if match is not None:
                cause = f"'{name}' is a name to avoid for '{term['name']}'"
                fix = f"write '{term['name']}' instead"
                findings.append(Finding("terms", cause, fix, path, line_of(text, match.start())))
    return findings


def check(files: dict[str, str], data: dict) -> list[Finding]:
    findings = []
    for path, text in files.items():
        findings.extend(forbidden(path, prose(text), data.get("term", [])))
    return findings


def read_terms(paper: Path) -> dict:
    try:
        data = tomllib.loads((paper / TERMS).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeError, tomllib.TOMLDecodeError) as error:
        raise ValueError(str(error)) from error
    terms = data.get("term", [])
    if not isinstance(terms, list) or not all(
        isinstance(term, dict)
        and isinstance(term.get("name"), str)
        and isinstance(term.get("avoid", []), list)
        and all(isinstance(name, str) for name in term.get("avoid", []))
        for term in terms
    ):
        raise ValueError("every [[term]] needs a 'name' and a list 'avoid'")
    return data


def has_terms(root: Path, config: Config) -> bool:
    paper = root / config.paper
    try:
        data = read_terms(paper)
    except ValueError:
        return True
    return bool(data.get("term")) and any(paper.rglob("*.tex"))


def run(diff: Diff, config: Config) -> list[Finding]:
    paper = diff.root / config.paper
    if not config.terms or not paper.is_dir():
        return []
    try:
        data = read_terms(paper)
    except ValueError as error:
        cause = f"invalid terms file ({error})"
        fix = "write [[term]] tables with name, definition and avoid"
        return [Finding("terms", cause, fix, str(PurePosixPath(config.paper, TERMS)), 1)]
    findings, files = [], {}
    for file in sorted(paper.rglob("*.tex")):
        if not file.is_file():
            continue
        path = file.relative_to(diff.root).as_posix()
        try:
            text = file.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            cause = "paper file is unreadable"
            findings.append(Finding("terms", cause, "restore readable UTF-8 text", path, 1))
            continue
        files[path] = text
    return findings + check(files, data)
