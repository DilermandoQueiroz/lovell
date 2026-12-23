import argparse
import re
import subprocess
import sys
from dataclasses import replace
from importlib import resources
from pathlib import Path

from lovell import config, diff, report

OK = "lovell review: ok"
TAIL_LINES = 30
FINDING = re.compile(r"(?:(?P<path>\S+?)(?::(?P<line>\d+))? )?review: (?P<cause>.+?) → (?P<fix>.+)")


class ReviewError(Exception):
    pass


def unified_diff(root: Path, changes: diff.Diff) -> str:
    tracked = diff.git(root, "diff", "--no-color", "--no-ext-diff", changes.base)
    untracked = diff.git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
    patches = [tracked] + [new_file_patch(root, path) for path in untracked if path]
    return "".join(patches)


def new_file_patch(root: Path, path: str) -> str:
    result = subprocess.run(
        ["git", "diff", "--no-color", "--no-ext-diff", "--no-index", "--", "/dev/null", path],
        cwd=root,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode not in (0, 1):
        raise diff.GitError(result.stderr.strip() or f"git diff --no-index {path} failed")
    return result.stdout


def build_prompt(root: Path, patch: str, manifest: str) -> str:
    sections = [resources.files("lovell").joinpath("review_prompt.md").read_text("utf-8")]
    claims = root / manifest
    if claims.is_file():
        sections.append(f"## {manifest}\n\n{claims.read_text('utf-8', errors='replace')}")
    sections.append(f"## Diff\n\n{patch}")
    return "\n".join(sections)


def tail(text: str) -> str:
    return "\n".join(text.splitlines()[-TAIL_LINES:])


def parse(answer: str) -> list[report.Finding]:
    lines = [line.rstrip() for line in answer.splitlines() if line.strip()]
    if lines == [OK]:
        return []
    if not lines:
        raise ReviewError("the reviewer gave an empty answer")
    findings: list[report.Finding] = []
    for line in lines:
        if line.startswith("  ") and findings:
            detail = "\n".join(filter(None, [findings[-1].detail, line.strip()]))
            findings[-1] = replace(findings[-1], detail=detail)
            continue
        match = FINDING.fullmatch(line)
        if not match:
            raise ReviewError(
                f"the reviewer's answer is not in lovell's finding format:\n{tail(answer)}"
            )
        number = match.group("line")
        findings.append(
            report.Finding(
                gate="review",
                cause=match.group("cause"),
                fix=match.group("fix"),
                path=match.group("path"),
                line=int(number) if number else None,
            )
        )
    return findings


def ask(root: Path, args: argparse.Namespace) -> list[report.Finding]:
    base = diff.resolve_base(root, args.base)
    settings = config.load(root, base)
    if not settings.reviewer:
        raise ReviewError(f'no reviewer set; add reviewer = "claude -p" to {config.FILENAME}')
    changes = diff.read(root, base)
    size = sum(len(change.added) + change.removed for change in changes.files)
    if size > settings.review_max_lines:
        raise ReviewError(
            f"the diff has {size} changed lines, above review_max_lines = "
            f"{settings.review_max_lines}; split the change or raise the limit"
        )
    prompt = build_prompt(root, unified_diff(root, changes), settings.claims_manifest)
    result = subprocess.run(
        settings.reviewer,
        shell=True,
        cwd=root,
        input=prompt,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        output = tail(result.stdout + result.stderr)
        raise ReviewError(f"`{settings.reviewer}` exited {result.returncode}:\n{output}")
    return parse(result.stdout)


def main(args: argparse.Namespace) -> int:
    try:
        root = Path(diff.git(Path.cwd(), "rev-parse", "--show-toplevel").strip())
        findings = ask(root, args)
    except (config.ConfigError, diff.GitError, ReviewError) as error:
        if args.json:
            print(report.error_json(str(error)))
        else:
            print(f"lovell: {error}", file=sys.stderr)
        return 2
    print(report.as_json(findings) if args.json else report.as_text(findings, "review"))
    return 1 if findings else 0
