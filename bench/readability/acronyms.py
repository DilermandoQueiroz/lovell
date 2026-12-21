import argparse
import gzip
import io
import json
import re
import subprocess
import sys
import tarfile
import time
import urllib.request
import xml.etree.ElementTree as ElementTree
from pathlib import Path, PurePosixPath

from lovell.gates import terms

HERE = Path(__file__).parent
CACHE = HERE / "cache"
RESULTS = HERE / "results"
COMMAND = "uv run python bench/readability/acronyms.py"
LISTING = (
    "https://export.arxiv.org/api/query?search_query=cat:cs.LG"
    "&sortBy=submittedDate&sortOrder=descending&start=0&max_results={count}"
)
EPRINT = "https://export.arxiv.org/e-print/{id}"
AGENT = "lovell-readability-bench/0.1"
PAUSE = 3.0
PAPERS = 50
LISTED = 100
ATOM = "{http://www.w3.org/2005/Atom}"
INPUT = re.compile(r"\\(?:input|include)\s*\{([^}]+)\}")
DEPTH = 5


class Fetcher:
    def __init__(self, cache: Path):
        self.cache = cache
        self.last = 0.0

    def get(self, url: str, name: str) -> bytes:
        path = self.cache / name
        if path.is_file():
            return path.read_bytes()
        time.sleep(max(0.0, self.last + PAUSE - time.monotonic()))
        request = urllib.request.Request(url, headers={"User-Agent": AGENT})
        with urllib.request.urlopen(request, timeout=60) as response:
            data = response.read()
        self.last = time.monotonic()
        self.cache.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return data


def listing(raw: bytes) -> list[dict]:
    root = ElementTree.fromstring(raw)
    return [
        {
            "id": entry.findtext(f"{ATOM}id", "").rsplit("/abs/", 1)[-1],
            "published": entry.findtext(f"{ATOM}published", ""),
            "title": " ".join(entry.findtext(f"{ATOM}title", "").split()),
        }
        for entry in root.iter(f"{ATOM}entry")
    ]


def decode(data: bytes) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def sources(data: bytes) -> dict[str, str]:
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as archive:
            return {
                PurePosixPath(member.name).as_posix(): decode(archive.extractfile(member).read())
                for member in archive.getmembers()
                if member.isfile() and member.name.lower().endswith(".tex")
            }
    except tarfile.TarError:
        pass
    try:
        text = decode(gzip.decompress(data))
    except (OSError, EOFError):
        return {}
    return {"main.tex": text} if "\\documentclass" in text else {}


def resolve(name: str, base: PurePosixPath, files: dict[str, str]) -> str | None:
    target = (base / name.strip()).as_posix()
    for candidate in (target, f"{target}.tex"):
        normal = PurePosixPath(candidate).as_posix().removeprefix("./")
        if normal in files:
            return normal
    return None


def flatten(name: str, files: dict[str, str], depth: int = 0) -> str:
    text = terms.blank(files[name], terms.COMMENT)
    if depth >= DEPTH:
        return text
    base = PurePosixPath(name).parent

    def include(match: re.Match) -> str:
        found = resolve(match[1], base, files) or resolve(match[1], PurePosixPath(), files)
        return flatten(found, files, depth + 1) if found else match[0]

    return INPUT.sub(include, text)


def main_file(files: dict[str, str]) -> str | None:
    roots = [
        name
        for name, text in files.items()
        if "\\documentclass" in terms.blank(text, terms.COMMENT) and "\\begin{document}" in text
    ]
    return max(roots, key=lambda name: (len(flatten(name, files)), name), default=None)


def fires(text: str, known: set[str]) -> list[str]:
    findings = terms.unexpanded("main.tex", terms.prose(text), set(known))
    return [finding.cause.split("'")[1] for finding in findings]


def commit() -> str:
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=HERE)
    status = subprocess.run(
        ["git", "status", "--porcelain", "--", "."], capture_output=True, text=True, cwd=HERE
    )
    return head.stdout.strip() + ("-dirty" if status.stdout.strip() else "")


def table(result: dict) -> str:
    total = result["summary"]
    lines = [
        "# Part B: the acronym rule on recent arXiv papers",
        "",
        f"Commit `{result['commit']}`, command `{result['command']}`,"
        f" listing fetched {result['listed_at']}.",
        "",
        "| arXiv id | Fires with the list | Fires without |",
        "|---|---|---|",
        *(
            f"| {paper['id']} | {paper['fires_with_list']} | {paper['fires_without_list']} |"
            for paper in result["papers"]
        ),
        "",
        f"{total['papers']} papers ({total['skipped']} skipped without a .tex source)."
        f" Mean fires per paper: {total['mean_with_list']} with the built-in list of"
        f" {total['list_size']}, {total['mean_without_list']} without.",
        f"Median with the list: {total['median_with_list']}."
        f" Papers with no fire: {total['clean_with_list']}.",
        f"Prediction B {'held' if total['prediction_held'] else 'refuted'}.",
        "",
    ]
    return "\n".join(lines)


def summarize(papers: list[dict], skipped: list[str]) -> dict:
    with_list = sorted(paper["fires_with_list"] for paper in papers)
    without = [paper["fires_without_list"] for paper in papers]
    mean = round(sum(with_list) / len(papers), 2)
    return {
        "papers": len(papers),
        "skipped": len(skipped),
        "list_size": len(terms.COMMON),
        "mean_with_list": mean,
        "mean_without_list": round(sum(without) / len(papers), 2),
        "median_with_list": with_list[len(with_list) // 2],
        "clean_with_list": with_list.count(0),
        "prediction_held": mean < 1,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the acronym rule on recent arXiv papers.")
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--out", type=Path, default=RESULTS)
    args = parser.parse_args(argv)
    fetcher = Fetcher(args.cache)
    entries = listing(fetcher.get(LISTING.format(count=LISTED), "listing.xml"))
    stamp = (args.cache / "listing.xml").stat().st_mtime
    listed_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(stamp))
    papers, skipped = [], []
    for entry in entries:
        if len(papers) == PAPERS:
            break
        files = sources(fetcher.get(EPRINT.format(id=entry["id"]), f"{entry['id']}.eprint"))
        main = main_file(files)
        if main is None:
            skipped.append(entry["id"])
            continue
        text = flatten(main, files)
        with_list, without = fires(text, terms.COMMON), fires(text, set())
        papers.append(
            {
                **entry,
                "main": main,
                "fires_with_list": len(with_list),
                "fires_without_list": len(without),
                "acronyms": with_list,
            }
        )
        print(f"{entry['id']}: {len(with_list)} with the list, {len(without)} without")
    if len(papers) < PAPERS:
        print(f"error: only {len(papers)} papers had a .tex source", file=sys.stderr)
        return 1
    result = {
        "commit": commit(),
        "command": COMMAND,
        "listing": LISTING.format(count=LISTED),
        "listed_at": listed_at,
        "skipped": skipped,
        "papers": papers,
        "summary": summarize(papers, skipped),
    }
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "b.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (args.out / "b.md").write_text(table(result), encoding="utf-8")
    print(table(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
