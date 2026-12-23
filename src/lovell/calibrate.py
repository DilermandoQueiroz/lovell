import argparse
import json
import math
import os
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

from lovell import config, diff, report
from lovell.gates import (
    GATES,
    budget,
    checks,
    citations,
    claims,
    figures,
    idle,
    knowledge,
    prereg,
    terms,
)
from lovell.gates.scope import excluded

SKIPPED = (
    checks.run,
    prereg.run,
    claims.run,
    citations.run,
    figures.run,
    terms.run,
    knowledge.run,
    idle.run,
)
CALIBRATED = tuple(gate for gate in GATES if gate not in SKIPPED)
PERCENTILE = 0.9


def gate_name(gate) -> str:
    return gate.__module__.rpartition(".")[2]


def recent_commits(root: Path, base: str, count: int) -> list[tuple[str, str]]:
    if not diff.has_commits(root) or count <= 0:
        return []
    empty_tree = diff.git(root, "hash-object", "-t", "tree", os.devnull).strip()
    listing = diff.git(
        root, "rev-list", "--first-parent", "--parents", f"--max-count={count}", base
    )
    commits = []
    for line in listing.splitlines():
        sha, *parents = line.split()
        commits.append((sha, parents[0] if parents else empty_tree))
    return commits


@contextmanager
def scratch_tree(root: Path) -> Iterator[Path]:
    with tempfile.TemporaryDirectory() as directory:
        tree = Path(directory) / "tree"
        diff.git(root, "worktree", "add", "--quiet", "--detach", "--no-checkout", str(tree))
        try:
            yield tree
        finally:
            diff.git(root, "worktree", "remove", "--force", str(tree))


def changed_lines(changes: diff.Diff, settings: config.Config) -> int:
    return sum(
        len(change.added) + change.removed
        for change in changes.files
        if PurePosixPath(change.path).name not in budget.LOCKFILES
        and not excluded(change.path, settings)
    )


def top_level(changes: diff.Diff) -> set[str]:
    entries = set()
    for change in changes.files:
        for path in (change.old_path, change.path):
            if path is None:
                continue
            first, separator, _ = path.partition("/")
            entries.add(first + separator)
    return entries


def percentile(values: list[int]) -> int | None:
    if not values:
        return None
    return sorted(values)[math.ceil(PERCENTILE * len(values)) - 1]


def calibrate(root: Path, base: str, count: int, settings: config.Config) -> dict:
    commits = recent_commits(root, base, count)
    failures = {gate_name(gate): 0 for gate in CALIBRATED}
    sizes = []
    scope: set[str] = set()
    if commits:
        with scratch_tree(root) as tree:
            for sha, parent in commits:
                diff.git(tree, "checkout", "--quiet", "--detach", "--force", sha)
                changes = diff.between(tree, parent, sha)
                for gate in CALIBRATED:
                    if gate(changes, settings):
                        failures[gate_name(gate)] += 1
                sizes.append(changed_lines(changes, settings))
                scope |= top_level(changes)
    return {
        "commits": len(commits),
        "failures": {name: count for name, count in failures.items() if count},
        "budget": percentile(sizes),
        "scope": sorted(scope),
    }


def as_text(result: dict) -> str:
    total = result["commits"]
    if not total:
        return "lovell calibrate: no commits to read"
    lines = [
        f"{name}: {failed} of {total} recent commits would fail"
        for name, failed in result["failures"].items()
    ]
    lines.append(f"budget = {result['budget']}")
    lines.append(f"scope = {json.dumps(result['scope'])}")
    return "\n".join(lines)


def main(args: argparse.Namespace) -> int:
    try:
        root = Path(diff.git(Path.cwd(), "rev-parse", "--show-toplevel").strip())
        base = diff.resolve_base(root, args.base)
        result = calibrate(root, base, args.last, config.load(root, base))
    except (config.ConfigError, diff.GitError) as error:
        if args.json:
            print(report.error_json(str(error)))
        else:
            print(f"lovell: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"version": report.SCHEMA_VERSION, "ok": True, **result}))
    else:
        print(as_text(result))
    return 0
