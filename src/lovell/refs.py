import argparse
import html
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import replace
from pathlib import Path
from xml.etree import ElementTree

from lovell import bib, config, diff, report
from lovell.gates import citations

CROSSREF = "https://api.crossref.org/works/"
DATACITE = "https://api.datacite.org/dois/"
ARXIV = "https://export.arxiv.org/api/query?id_list="
ATOM = "{http://www.w3.org/2005/Atom}"
TIMEOUT_SECONDS = 10
USER_AGENT = "lovell (https://github.com/DilermandoQueiroz/lovell)"
LATEX_COMMAND = re.compile(r"\\(?:[A-Za-z]+|.)")
NOT_ALPHANUMERIC = re.compile(r"[\W_]+")
MARKUP = re.compile(r"<[^>]*>")
ENTITY = re.compile(r"&#?\w+;")
ARXIV_DOI_PREFIX = "10.48550/"
DOI_LINK = re.compile(r"^https?://(?:dx\.)?doi\.org/", re.IGNORECASE)


class RefsError(Exception):
    pass


def fetch(url: str) -> bytes | None:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise RefsError(f"{url} answered HTTP {error.code}") from error
    except OSError as error:
        reason = error.reason if isinstance(error, urllib.error.URLError) else error
        raise RefsError(f"could not reach {url} ({reason})") from error


def crossref(doi: str) -> tuple[str, str] | None:
    body = fetch(CROSSREF + urllib.parse.quote(doi))
    if body is None:
        return None
    try:
        work = json.loads(body)["message"]
        title = (work.get("title") or [""])[0]
        year = work.get("issued", {}).get("date-parts", [[None]])[0][0]
    except (ValueError, LookupError, TypeError, AttributeError) as error:
        raise RefsError(f"Crossref gave an unreadable answer for '{doi}'") from error
    return title, "" if year is None else str(year)


def datacite(doi: str) -> tuple[str, str] | None:
    body = fetch(DATACITE + urllib.parse.quote(doi))
    if body is None:
        return None
    try:
        work = json.loads(body)["data"]["attributes"]
        title = (work.get("titles") or [{}])[0].get("title") or ""
        title = ENTITY.sub(lambda entity: html.unescape(entity.group()), title)
        year = work.get("publicationYear")
    except (ValueError, LookupError, TypeError, AttributeError) as error:
        raise RefsError(f"DataCite gave an unreadable answer for '{doi}'") from error
    return title, "" if year is None else str(year)


def registered(doi: str) -> tuple[str, tuple[str, str] | None]:
    if doi.startswith(ARXIV_DOI_PREFIX):
        return "DataCite", datacite(doi)
    if found := crossref(doi):
        return "Crossref", found
    if found := datacite(doi):
        return "DataCite", found
    return "Crossref", None


def arxiv(eprint: str) -> tuple[str, str] | None:
    body = fetch(ARXIV + urllib.parse.quote(eprint))
    if body is None:
        return None
    try:
        feed = ElementTree.fromstring(body)
    except ElementTree.ParseError as error:
        raise RefsError(f"arXiv gave an unreadable answer for '{eprint}'") from error
    for entry in feed.iter(f"{ATOM}entry"):
        if "/api/errors" not in entry.findtext(f"{ATOM}id", ""):
            return entry.findtext(f"{ATOM}title", ""), entry.findtext(f"{ATOM}published", "")[:4]
    return None


def normalized(title: str) -> str:
    text = unicodedata.normalize("NFKD", LATEX_COMMAND.sub("", MARKUP.sub("", title)).casefold())
    return NOT_ALPHANUMERIC.sub("", "".join(c for c in text if not unicodedata.combining(c)))


def finding(entry: bib.Entry, cause: str, fix: str, detail: str = "") -> report.Finding:
    return report.Finding("refs", cause, fix, line=entry.line, detail=detail)


def verify(entry: bib.Entry) -> list[report.Finding]:
    if doi := DOI_LINK.sub("", entry.fields.get("doi", "").strip()):
        field, identifier = "doi", doi
        source, found = registered(doi)
    elif eprint := entry.fields.get("eprint", "").strip():
        source, field, identifier, found = "arXiv", "eprint", eprint, arxiv(eprint)
    else:
        return []
    if found is None:
        cause = f"{source} has no record of '{identifier}'"
        detail = "DataCite has no record of it either" if source == "Crossref" else ""
        return [finding(entry, cause, f"correct the {field} of '{entry.key}'", detail)]
    title, year = found
    findings = []
    expected = entry.fields.get("title", "")
    if expected and normalized(expected) != normalized(title):
        cause = f"{source} title is '{' '.join(title.split())}'"
        findings.append(finding(entry, cause, f"correct the title or the {field} of '{entry.key}'"))
    expected = entry.fields.get("year", "").strip()
    if expected and year and expected != year:
        cause = f"{source} year is {year}"
        findings.append(finding(entry, cause, f"correct the year or the {field} of '{entry.key}'"))
    return findings


def check(root: Path) -> list[report.Finding]:
    settings = config.load_current(root)
    paper, bibliography = root / settings.paper, settings.bibliography
    if not paper.is_dir():
        return []
    _, cited = citations.read_citations(root, paper)
    if not cited:
        return []
    try:
        entries = bib.parse((root / bibliography).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise RefsError(f"cannot read {bibliography}: {error}") from error
    keys = dict.fromkeys(key for _, _, key in cited)
    chosen = sorted((entries[key] for key in keys if key in entries), key=lambda e: e.line)
    return [replace(found, path=bibliography) for entry in chosen for found in verify(entry)]


def main(args: argparse.Namespace) -> int:
    try:
        root = Path(diff.git(Path.cwd(), "rev-parse", "--show-toplevel").strip())
        findings = check(root)
    except (config.ConfigError, diff.GitError, RefsError) as error:
        if args.json:
            print(report.error_json(str(error)))
        else:
            print(f"lovell: {error}", file=sys.stderr)
        return 2
    print(report.as_json(findings) if args.json else report.as_text(findings, "refs"))
    return 1 if findings else 0
