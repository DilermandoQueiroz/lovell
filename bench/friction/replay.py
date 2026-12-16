import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

HERE = Path(__file__).parent
LOVELL_ROOT = HERE.parent.parent
SAMPLE = HERE / "sample.json"
RESULTS = HERE / "results.json"
CACHE = Path(tempfile.gettempdir()) / "lovell-friction"
REPOSITORIES = (
    "pallets/click",
    "python-attrs/attrs",
    "psf/black",
    "pytest-dev/pytest",
    "pydantic/pydantic",
    "pypa/pip",
    "python-poetry/poetry",
    "mitmproxy/mitmproxy",
    "saleor/saleor",
    "home-assistant/core",
)
PER_REPOSITORY = 30
MAX_PAGES = 10
TRUNCATION = "…"
POLICY = "lovell.toml"
ARMS = {
    "budget-200": "budget = 200\n",
    "budget-400": "budget = 400\n",
    "budget-800": "budget = 800\n",
    "comments": "comments = true\n",
}
PREDICTED_BUDGET_400 = 0.20
REFUTING_BUDGET_400 = 0.30
PREDICTED_COMMENTS = 0.40
LOCKFILES = frozenset(
    {
        "uv.lock",
        "poetry.lock",
        "Pipfile.lock",
        "package-lock.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "Cargo.lock",
        "go.sum",
        "Gemfile.lock",
        "composer.lock",
    }
)
BOT_LOGIN = re.compile(
    r"\[bot\]$|-bot$|^(dependabot|renovate|pre-commit-ci|github-actions)$", re.IGNORECASE
)
RELEASE_TITLE = re.compile(
    r"^\W*(chore\(release\)|prepare (for )?release|release|bump version)(?!\w)[:\s]*"
    r"(bump version)?( to)?\s*v?\d+\.\d+",
    re.IGNORECASE,
)
QUERY = """
query($owner: String!, $name: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequests(states: MERGED, orderBy: {field: UPDATED_AT, direction: DESC},
                 first: 100, after: $cursor) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number title mergedAt updatedAt baseRefName
        author { login __typename }
        mergeCommit { oid }
        commits(first: 100) { totalCount nodes { commit { messageHeadline } } }
      }
    }
  }
}
"""
GIT_ENV = {"GIT_TERMINAL_PROMPT": "0", "GIT_ADVICE": "0"}
ATTEMPTS = 4
WORKERS = 4


class ReplayError(Exception):
    pass


def is_human(pull: dict) -> bool:
    author = pull.get("author") or {}
    return author.get("__typename") == "User" and not BOT_LOGIN.search(author.get("login", ""))


def is_release(pull: dict) -> bool:
    return RELEASE_TITLE.match(pull["title"]) is not None


def eligible(pulls: list[dict]) -> list[dict]:
    kept = [pull for pull in pulls if pull.get("mergeCommit") and is_human(pull)]
    kept = [pull for pull in kept if not is_release(pull)]
    return sorted(kept, key=lambda pull: pull["mergedAt"], reverse=True)


def pick(pulls: list[dict], count: int) -> list[dict] | None:
    chosen = eligible(pulls)[:count]
    if len(chosen) < count:
        return None
    oldest_update = min(pull["updatedAt"] for pull in pulls)
    if chosen[-1]["mergedAt"] < oldest_update:
        return None
    return chosen


def sample_entry(repository: str, pull: dict) -> dict:
    return {
        "repository": repository,
        "number": pull["number"],
        "title": pull["title"],
        "author": pull["author"]["login"],
        "merged_at": pull["mergedAt"],
        "base_branch": pull["baseRefName"],
        "merge_commit": pull["mergeCommit"]["oid"],
        "commits": pull["commits"]["totalCount"],
        "headlines": [node["commit"]["messageHeadline"] for node in pull["commits"]["nodes"]],
    }


def same_subject(headline: str, subject: str) -> bool:
    if headline.endswith(TRUNCATION):
        return subject.startswith(headline.removesuffix(TRUNCATION))
    return subject == headline


def depth(parents: int, commits: int, headlines: list[str], subjects: list[str]) -> int:
    if parents > 1 or commits < 2 or len(headlines) != commits or len(subjects) < commits:
        return 1
    pairs = zip(headlines[::-1], subjects, strict=False)
    return commits if all(same_subject(headline, subject) for headline, subject in pairs) else 1


def changed_lines(numstat: str) -> int:
    total = 0
    for line in numstat.splitlines():
        added, removed, path = line.split("\t", 2)
        if PurePosixPath(path).name in LOCKFILES or added == "-":
            continue
        total += int(added) + int(removed)
    return total


def blocked(pull: dict, arm: str) -> bool | None:
    outcome = pull["arms"].get(arm, {})
    if "error" in outcome or "findings" not in outcome:
        return None
    return bool(outcome["findings"])


def block_rate(pulls: list[dict], arm: str) -> tuple[int, int]:
    outcomes = [blocked(pull, arm) for pull in pulls]
    replayed = [outcome for outcome in outcomes if outcome is not None]
    return sum(replayed), len(replayed)


def verdict(budget_400: float, comments: float) -> str:
    if budget_400 > REFUTING_BUDGET_400:
        held = "refuted: budget = 400 blocks more than 30%"
    elif budget_400 < PREDICTED_BUDGET_400:
        held = "held: budget = 400 blocks fewer than 20%"
    else:
        held = "not refuted, not as predicted: budget = 400 blocks 20% to 30%"
    side = "above" if comments > PREDICTED_COMMENTS else "not above"
    return f"{held}; comments = true blocks {comments:.0%}, {side} the predicted 40%"


def run(args: list[str], cwd: Path) -> str:
    result = subprocess.run(
        args, cwd=cwd, env={**os.environ, **GIT_ENV}, capture_output=True, text=True
    )
    if result.returncode != 0:
        raise ReplayError(f"{' '.join(args)} exited {result.returncode}: {result.stderr.strip()}")
    return result.stdout


def git(cwd: Path, *args: str) -> str:
    return run(["git", *args], cwd)


def retried(cwd: Path, *args: str) -> str:
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return git(cwd, *args)
        except ReplayError:
            if attempt == ATTEMPTS:
                raise
            time.sleep(10 * attempt)
    raise AssertionError


def fetch_page(repository: str, cursor: str | None) -> dict:
    owner, name = repository.split("/")
    args = ["gh", "api", "graphql", "-F", f"owner={owner}", "-F", f"name={name}"]
    args += ["-f", f"query={QUERY}"] + ([] if cursor is None else ["-F", f"cursor={cursor}"])
    return json.loads(run(args, HERE))["data"]["repository"]["pullRequests"]


def select_repository(repository: str) -> list[dict]:
    pulls: list[dict] = []
    cursor = None
    for _ in range(MAX_PAGES):
        page = fetch_page(repository, cursor)
        pulls += page["nodes"]
        chosen = pick(pulls, PER_REPOSITORY)
        if chosen is not None:
            return [sample_entry(repository, pull) for pull in chosen]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
    raise ReplayError(f"{repository}: fewer than {PER_REPOSITORY} eligible merged pull requests")


def select() -> int:
    sample = [entry for repository in REPOSITORIES for entry in select_repository(repository)]
    SAMPLE.write_text(json.dumps(sample, indent=1) + "\n", encoding="utf-8")
    for repository in REPOSITORIES:
        entries = [entry for entry in sample if entry["repository"] == repository]
        newest, oldest = entries[0], entries[-1]
        print(
            f"| {repository} | #{oldest['number']} {oldest['merged_at'][:10]} "
            f"`{oldest['merge_commit'][:12]}` | #{newest['number']} {newest['merged_at'][:10]} "
            f"`{newest['merge_commit'][:12]}` |"
        )
    return 0


def clone(repository: str) -> Path:
    path = CACHE / repository.replace("/", "__")
    if not (path / ".git").exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        url = f"https://github.com/{repository}.git"
        partial = path.with_name(f"{path.name}.partial")
        options = ("--quiet", "--filter=blob:none", "--no-checkout")
        for attempt in range(1, ATTEMPTS + 1):
            shutil.rmtree(partial, ignore_errors=True)
            try:
                git(CACHE, "clone", *options, url, partial.name)
                break
            except ReplayError:
                if attempt == ATTEMPTS:
                    raise
                time.sleep(10 * attempt)
        partial.rename(path)
    exclude = path / ".git" / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    patterns = exclude.read_text(encoding="utf-8").splitlines() if exclude.exists() else []
    if f"/{POLICY}" not in patterns:
        with exclude.open("a", encoding="utf-8") as handle:
            handle.write(f"\n/{POLICY}\n")
    return path


def ensure_commit(path: Path, commit: str) -> None:
    try:
        git(path, "cat-file", "-e", f"{commit}^{{commit}}")
    except ReplayError:
        retried(path, "fetch", "--quiet", "--filter=blob:none", "origin", commit)


def check(path: Path, base: str, policy: str) -> dict:
    (path / POLICY).write_text(policy, encoding="utf-8")
    command = [sys.executable, "-m", "lovell", "check", "--json", "--base", base]
    result = subprocess.run(command, cwd=path, capture_output=True, text=True)
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        return {"error": f"exit {result.returncode}: {result.stderr.strip()[-500:]}"}
    if data.get("error"):
        return {"error": data["error"]}
    return {"findings": data["findings"]}


def replay_pull(path: Path, entry: dict) -> dict:
    merge = entry["merge_commit"]
    record = {key: entry[key] for key in ("repository", "number", "title", "author", "merged_at")}
    try:
        ensure_commit(path, merge)
        retried(path, "checkout", "--quiet", "--force", "--detach", merge)
        git(path, "clean", "--quiet", "-ffdx")
        parents = len(git(path, "rev-list", "--parents", "-n", "1", merge).split()) - 1
        subjects = git(path, "log", "--first-parent", "--format=%s", f"-n{entry['commits']}", merge)
        steps = depth(parents, entry["commits"], entry["headlines"], subjects.splitlines())
        base = git(path, "rev-parse", f"{merge}~{steps}").strip()
        if git(path, "ls-tree", "--name-only", base, POLICY).strip():
            raise ReplayError(f"{POLICY} is committed on the base")
        numstat = retried(path, "diff", "--numstat", "--no-renames", base, merge)
    except ReplayError as error:
        return {**record, "error": str(error), "arms": {}}
    arms = {arm: check(path, base, policy) for arm, policy in ARMS.items()}
    return {
        **record,
        "merge": merge,
        "base": base,
        "depth": steps,
        "parents": parents,
        "changed": changed_lines(numstat),
        "arms": arms,
    }


def replay_repository(repository: str, entries: list[dict]) -> list[dict]:
    path = clone(repository)
    records = []
    for entry in entries:
        records.append(replay_pull(path, entry))
        print(f"{repository}#{entry['number']}", file=sys.stderr, flush=True)
    return records


def lovell_commit() -> dict:
    commit = git(LOVELL_ROOT, "rev-parse", "HEAD").strip()
    dirty = git(LOVELL_ROOT, "status", "--porcelain", "--untracked-files=no", "src").strip()
    return {"commit": commit, "clean_src": not dirty}


def replay() -> int:
    sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
    groups = {
        repository: [e for e in sample if e["repository"] == repository]
        for repository in REPOSITORIES
    }
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = [
            pool.submit(replay_repository, repo, entries) for repo, entries in groups.items()
        ]
        pulls = [record for future in futures for record in future.result()]
    results = {
        "lovell": lovell_commit(),
        "command": "uv run python bench/friction/replay.py replay",
        "arms": ARMS,
        "pulls": pulls,
    }
    RESULTS.write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8")
    print(report(results))
    return 0


def url(pull: dict) -> str:
    return f"https://github.com/{pull['repository']}/pull/{pull['number']}"


def report(results: dict) -> str:
    pulls = results["pulls"]
    lines = [
        "| Arm | Replayed | Blocked | Block rate | Findings by gate |",
        "|---|---|---|---|---|",
    ]
    rates = {}
    for arm in ARMS:
        count, total = block_rate(pulls, arm)
        rates[arm] = count / total if total else 0.0
        gates = Counter(
            finding["gate"]
            for pull in pulls
            for finding in pull["arms"].get(arm, {}).get("findings", [])
        )
        by_gate = ", ".join(f"{gate} {number}" for gate, number in sorted(gates.items())) or "—"
        lines.append(f"| `{arm}` | {total} | {count} | {rates[arm]:.1%} | {by_gate} |")
    errors = [pull for pull in pulls if "error" in pull]
    lines += ["", f"Pull requests not replayed: {len(errors)}."]
    lines += [f"- {url(pull)}: {pull['error']}" for pull in errors]
    lines += ["", "| Repository | " + " | ".join(f"`{arm}`" for arm in ARMS) + " |"]
    lines.append("|---" * (len(ARMS) + 1) + "|")
    for repository in REPOSITORIES:
        own = [pull for pull in pulls if pull["repository"] == repository]
        cells = []
        for arm in ARMS:
            count, total = block_rate(own, arm)
            cells.append(f"{count}/{total}")
        lines.append(f"| {repository} | " + " | ".join(cells) + " |")
    replayed = [pull for pull in pulls if "changed" in pull]
    sizes = sorted(pull["changed"] for pull in replayed)
    if sizes:
        lines += ["", f"Changed lines: median {sizes[len(sizes) // 2]}, max {sizes[-1]}."]
    lines += ["", "Largest budget causes:", ""]
    for pull in sorted(replayed, key=lambda pull: pull["changed"], reverse=True)[:10]:
        lines.append(f"- {url(pull)} {pull['changed']} lines: {pull['title']}")
    lines += ["", "Largest comments causes:", ""]
    commented = [(pull, pull["arms"]["comments"].get("findings", [])) for pull in replayed]
    commented.sort(key=lambda item: len(item[1]), reverse=True)
    for pull, findings in commented[:10]:
        causes = Counter(finding["cause"] for finding in findings)
        summary = ", ".join(f"{cause} {number}" for cause, number in sorted(causes.items()))
        lines.append(f"- {url(pull)} {summary or 'none'}: {pull['title']}")
    lines += ["", f"Verdict: {verdict(rates['budget-400'], rates['comments'])}."]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="replay")
    parser.add_argument("command", choices=("select", "replay", "report"))
    command = parser.parse_args(argv).command
    if command == "select":
        return select()
    if command == "replay":
        return replay()
    print(report(json.loads(RESULTS.read_text(encoding="utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
