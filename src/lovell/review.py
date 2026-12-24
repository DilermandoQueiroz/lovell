import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import replace
from importlib import resources
from pathlib import Path

from lovell import config, diff, report

OK = "lovell review: ok"
TAIL_LINES = 30
PATCH_OPTIONS = ("--no-color", "--no-ext-diff", "--no-textconv")
FINDING = re.compile(r"(?:(?P<path>\S+?)(?::(?P<line>\d+))? )?review: (?P<cause>.+?) → (?P<fix>.+)")


class ReviewError(Exception):
    pass


def unified_diff(root: Path, changes: diff.Diff) -> str:
    tracked = diff.git(root, "diff", *PATCH_OPTIONS, changes.base)
    untracked = diff.git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
    patches = [tracked] + [new_file_patch(root, path) for path in untracked if path]
    return "".join(patches)


def quoted(name: str) -> str:
    return name if name.isprintable() and not set(name) & {'"', "\\"} else json.dumps(name)


def new_link_patch(path: str, target: str) -> str:
    old, new = quoted(f"a/{path}"), quoted(f"b/{path}")
    lines = target.split("\n")
    return (
        f"diff --git {old} {new}\nnew file mode 120000\n--- /dev/null\n+++ {new}\n"
        f"@@ -0,0 +1,{len(lines)} @@\n"
        + "".join(f"+{line}\n" for line in lines)
        + "\\ No newline at end of file\n"
    )


def new_file_patch(root: Path, path: str) -> str:
    if (root / path).is_symlink():
        return new_link_patch(path, os.readlink(root / path))
    if path.endswith("/"):
        return ""
    result = subprocess.run(
        ["git", "diff", *PATCH_OPTIONS, "--no-index", "--", "/dev/null", path],
        cwd=root,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode not in (0, 1):
        raise diff.GitError(result.stderr.strip() or f"git diff --no-index {path} failed")
    return result.stdout


def check_ignore(folder: Path, path: Path) -> int:
    command = ["git", "check-ignore", "--quiet", "--", f"./{path.relative_to(folder)}"]
    return subprocess.run(command, cwd=folder, capture_output=True).returncode


def is_private(home: Path, path: Path) -> bool:
    return (
        ".git" in path.relative_to(home).parts
        or check_ignore(home, path) == 0
        or check_ignore(path.parent, path) != 1
    )


def read_manifest(root: Path, manifest: str) -> str | None:
    home = Path(os.path.realpath(root))
    path = Path(os.path.realpath(root / manifest))
    if not path.is_relative_to(home):
        raise ReviewError(
            f"{manifest} leads outside the repository, to {path}; "
            "replace the link with a file in the repository"
        )
    if not path.is_file():
        return None
    if is_private(home, path):
        raise ReviewError(
            f"{manifest} is read from {path.relative_to(home)}, which git keeps out of the "
            "repository; use a file that git does not ignore"
        )
    return path.read_text("utf-8", errors="replace")


def build_prompt(root: Path, patch: str, manifest: str) -> str:
    sections = [resources.files("lovell").joinpath("review_prompt.md").read_text("utf-8")]
    claims = read_manifest(root, manifest)
    if claims is not None:
        sections.append(f"## {manifest}\n\n{claims}")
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
