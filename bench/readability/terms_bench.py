import argparse
import json
import subprocess
import sys
import tomllib
from dataclasses import replace
from pathlib import Path

import build

from lovell.gates import terms

HERE = Path(__file__).parent
RESULTS = HERE / "results"
COMMAND = "uv run python bench/readability/terms_bench.py"
ACRONYM = "PAE"
LONG_FORM = "planted acronym example"
USE = f"The {ACRONYM} setting is reported for comparison."
DEFINITION = f"We also define a {LONG_FORM} ({ACRONYM}) setting."
FLAWS = ("D1", "D3", "acronym")
DECOYS = ("reference", "K1", "K2", "K3", "verb", "expanded")


def commit() -> str:
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=HERE)
    status = subprocess.run(
        ["git", "status", "--porcelain", "--", "."], capture_output=True, text=True, cwd=HERE
    )
    return head.stdout.strip() + ("-dirty" if status.stdout.strip() else "")


def paragraphs(blocks: list[build.Block]) -> list[int]:
    return [index for index, block in enumerate(blocks) if block.kind == "paragraph"]


def appended(text: str, additions: dict[int, str]) -> str:
    blocks = build.parse(text)
    chosen = paragraphs(blocks)
    for position, sentence in additions.items():
        index = chosen[position]
        blocks[index] = replace(blocks[index], text=f"{blocks[index].text} {sentence}")
    return build.render(blocks)


def middle(text: str) -> int:
    return len(paragraphs(build.parse(text))) // 2


def unused(text: str) -> str:
    if build.word(ACRONYM).search(text) or ACRONYM in terms.COMMON:
        raise build.BuildError(f"{ACRONYM} already occurs or is a common acronym")
    return text


def planted(text: str) -> str:
    return appended(unused(text), {middle(text): USE})


def expanded(text: str) -> str:
    return appended(unused(text), {0: DEFINITION, middle(text): USE})


def in_verb(text: str, name: str) -> str:
    if "|" in name:
        raise build.BuildError(f"avoid name {name!r} holds the \\verb delimiter")
    return appended(text, {middle(text): f"Its log key is \\verb|{name}|."})


def cases(files: dict[str, str]) -> dict[str, tuple[str, list[str]]]:
    data = tomllib.loads(files["terms.toml"])
    quotes = {
        entry["id"]: entry["quotes"] for entry in tomllib.loads(files["manifest.toml"])["variant"]
    }
    reference = files["reference.tex"]
    avoid = data["term"][0]["avoid"][0]
    return {
        "D1": (files["D1.tex"], quotes["D1"]),
        "D3": (files["D3.tex"], quotes["D3"]),
        "acronym": (planted(reference), [ACRONYM]),
        "reference": (reference, []),
        "K1": (files["K1.tex"], []),
        "K2": (files["K2.tex"], []),
        "K3": (files["K3.tex"], []),
        "verb": (in_verb(reference, avoid), []),
        "expanded": (expanded(reference), []),
    }


def matches(cause: str, quotes: list[str]) -> bool:
    return any(f"'{quote}'" in cause for quote in quotes)


def score(files: dict[str, str]) -> dict[str, dict]:
    data = tomllib.loads(files["terms.toml"])
    baseline = {finding.cause for finding in terms.check({"": files["reference.tex"]}, data)}
    result = {}
    for name, (text, quotes) in cases(files).items():
        findings = terms.check({f"{name}.tex": text}, data)
        causes = [f"{finding.line}: {finding.cause}" for finding in findings]
        added = [finding.cause for finding in findings if finding.cause not in baseline]
        entry = {"kind": "flaw" if name in FLAWS else "decoy", "findings": causes, "new": added}
        if name in FLAWS:
            entry["caught"] = any(matches(finding.cause, quotes) for finding in findings)
        else:
            entry["flagged"] = bool(findings)
        result[name] = entry
    return result


def summary(references: dict[str, dict]) -> dict:
    caught = sum(
        case.get("caught", False) for cases in references.values() for case in cases.values()
    )
    flaws = len(references) * len(FLAWS)
    flagged = sum(
        case.get("flagged", False) for cases in references.values() for case in cases.values()
    )
    decoys = len(references) * len(DECOYS)
    missed = [
        f"{ref}/{name}"
        for ref, cases in references.items()
        for name, case in cases.items()
        if case.get("caught") is False
    ]
    beyond = sum(
        bool(case["new"])
        for cases in references.values()
        for case in cases.values()
        if case["kind"] == "decoy"
    )
    return {
        "flaws": flaws,
        "caught": caught,
        "recall": round(caught / flaws, 3),
        "decoys": decoys,
        "decoys_flagged": flagged,
        "decoys_with_new_findings": beyond,
        "missed": missed,
        "prediction_held": caught == flaws and flagged == 0,
    }


def table(result: dict) -> str:
    lines = [
        "# Part A: the `terms` gate on the corpus",
        "",
        f"Commit `{result['commit']}`, command `{result['command']}`.",
        "",
        "| Reference | "
        + " | ".join(FLAWS)
        + " | Recall | "
        + " | ".join(DECOYS)
        + " | Decoys flagged |",
        "|---" * (len(FLAWS) + len(DECOYS) + 3) + "|",
    ]
    for ref, cases in result["references"].items():
        flaws = ["caught" if cases[name]["caught"] else "missed" for name in FLAWS]
        decoys = [
            f"{'flagged' if cases[name]['flagged'] else 'clean'} ({len(cases[name]['new'])} new)"
            for name in DECOYS
        ]
        recall = sum(cases[name]["caught"] for name in FLAWS)
        flagged = sum(cases[name]["flagged"] for name in DECOYS)
        row = [ref, *flaws, f"{recall}/{len(FLAWS)}", *decoys, f"{flagged}/{len(DECOYS)}"]
        lines.append("| " + " | ".join(row) + " |")
    total = result["summary"]
    lines += [
        "",
        f"Total: {total['caught']}/{total['flaws']} flaws caught (recall {total['recall']}),"
        f" {total['decoys_flagged']}/{total['decoys']} decoys flagged.",
        f"Decoys with a finding their reference does not have: {total['decoys_with_new_findings']}"
        f"/{total['decoys']}. A cell reads flagged or clean, then the count of such new findings.",
        f"Prediction A {'held' if total['prediction_held'] else 'refuted'}.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the terms gate on the readability corpus.")
    parser.add_argument("--corpus", type=Path, default=build.CORPUS)
    parser.add_argument("--out", type=Path, default=RESULTS)
    args = parser.parse_args(argv)
    try:
        references = {
            directory.name: score(build.build(build.load(directory)))
            for directory in build.discover(args.corpus)
        }
    except build.BuildError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    result = {"commit": commit(), "command": COMMAND, "references": references}
    result["summary"] = summary(references)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "a.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (args.out / "a.md").write_text(table(result), encoding="utf-8")
    print(table(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
