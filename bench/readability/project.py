import argparse
import sys
import tomllib
from pathlib import Path

import build


def codenames(terms: list[dict]) -> dict[str, str]:
    chosen = [term["name"] for term in terms[1:3]]
    return dict(zip(build.CODENAMES, chosen, strict=True))


def readme(terms: list[dict], key: list[dict]) -> str:
    questions = [question["text"] for question in key if question.get("kind") == "result"]
    lines = [
        "# Project",
        "",
        f"Goal: measure {terms[0]['name']} and the results below, and report them in a paper.",
        "",
        "Questions the paper must answer:",
        "",
        *(f"- {text}" for text in questions),
        "",
        "Names are in `GLOSSARY.md`. Experiment notes are in `notes/`.",
    ]
    return "\n".join(lines) + "\n"


def glossary(terms: list[dict]) -> str:
    lines = ["# Glossary", ""]
    for term in terms:
        lines += [f"## {term['name']}", "", term["definition"], ""]
        if term.get("avoid"):
            lines += ["Also called: " + ", ".join(term["avoid"]) + ".", ""]
    lines += ["## Codenames", ""]
    lines += [f"- `{code}`: {name}." for code, name in codenames(terms).items()]
    return "\n".join(lines) + "\n"


def note(index: int, question: dict, terms: list[dict]) -> str:
    first = terms[0]
    aliases = [first["name"], *first.get("avoid", [])]
    alias = aliases[index % len(aliases)]
    run, cfg = build.CODENAMES
    lines = [
        f"# Experiment {index}",
        "",
        f"Setup: {run} with {cfg}, tracking {alias}.",
        "",
        f"Question: {question['text']}",
        "",
        f"Result: {question.get('number') or ', '.join(question.get('answer', []))}.",
    ]
    return "\n".join(lines) + "\n"


def tree(terms: list[dict], key: list[dict]) -> dict[str, str]:
    results = [question for question in key if question.get("kind") == "result"]
    files = {"README.md": readme(terms, key), "GLOSSARY.md": glossary(terms)}
    for index, question in enumerate(results, start=1):
        files[f"notes/{index:02d}.md"] = note(index, question, terms)
    return files


def load(directory: Path) -> dict[str, str]:
    terms = tomllib.loads((directory / "terms.toml").read_text(encoding="utf-8"))["term"]
    key = tomllib.loads((directory / "key.toml").read_text(encoding="utf-8"))["question"]
    return tree(terms, key)


def write(files: dict[str, str], root: Path) -> None:
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write the project tree of a built reference.")
    parser.add_argument("reference", type=Path, help="a directory under build/")
    parser.add_argument("out", type=Path)
    args = parser.parse_args(argv)
    write(load(args.reference), args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
