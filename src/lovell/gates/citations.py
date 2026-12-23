import re
from pathlib import Path

from lovell import bib
from lovell.config import Config
from lovell.diff import Diff
from lovell.report import Finding

COMMANDS = "cite|citep|citet|citealp|citeauthor|citeyear|parencite|textcite|autocite|nocite"
COMMENT = re.compile(r"(?<!\\)%.*")
CITATION = re.compile(rf"\\(?:{COMMANDS})\*?(?:\s*\[[^\]]*\])*\s*\{{([^}}]*)\}}")


def read_citations(root: Path, paper: Path) -> tuple[list[Finding], list[tuple[str, int, str]]]:
    findings = []
    citations = []
    for file in sorted(paper.rglob("*.tex")):
        if not file.is_file():
            continue
        path = file.relative_to(root).as_posix()
        try:
            lines = file.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            findings.append(
                Finding(
                    "citations", "paper file is unreadable", "restore readable UTF-8 text", path, 1
                )
            )
            continue
        for line, text in enumerate(lines, start=1):
            for keys in CITATION.findall(COMMENT.sub("", text)):
                for key in (key.strip() for key in keys.split(",")):
                    if key and key != "*":
                        citations.append((path, line, key))
    return findings, citations


def has_citations(root: Path, config: Config) -> bool:
    return any(read_citations(root, root / config.paper))


def run(diff: Diff, config: Config) -> list[Finding]:
    paper = diff.root / config.paper
    bibliography = config.bibliography
    if not config.citations or not paper.is_dir():
        return []
    findings, citations = read_citations(diff.root, paper)
    if not citations:
        return findings
    fix = f"add an entry for every cited key to {bibliography}"
    try:
        entries = bib.parse((diff.root / bibliography).read_text(encoding="utf-8"))
    except FileNotFoundError:
        cause = "bibliography is missing while keys are cited"
        return [*findings, Finding("citations", cause, fix, bibliography, 1)]
    except (OSError, ValueError) as error:
        cause = error.strerror if isinstance(error, OSError) else str(error)
        cause = f"invalid bibliography ({cause})"
        return [*findings, Finding("citations", cause, "write valid BibTeX", bibliography, 1)]
    for path, line, key in citations:
        if key not in entries:
            cause = f"key '{key}' is not in {bibliography}"
            fix = f"add '{key}' to {bibliography} or correct the citation"
            findings.append(Finding("citations", cause, fix, path, line))
    cited = [
        entries[key] for key in dict.fromkeys(key for _, _, key in citations) if key in entries
    ]
    for entry in sorted(cited, key=lambda entry: entry.line):
        if not entry.fields.get("doi", "").strip() and not entry.fields.get("eprint", "").strip():
            findings.append(
                Finding(
                    "citations",
                    f"entry '{entry.key}' has neither a doi nor an eprint",
                    f"add the DOI as doi or the arXiv id as eprint to '{entry.key}'",
                    bibliography,
                    entry.line,
                )
            )
    return findings
