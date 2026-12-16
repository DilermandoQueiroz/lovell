import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

HERE = Path(__file__).parent
TASKS = HERE / "tasks"
RESULTS = HERE / "results"
ARMS = ("bare", "lovell", "gates-only")
CHECK = "python3 -m unittest discover -s tests -q"
POLICY = f'check = "{CHECK}"\ncomments = true\n'
PROMPT = (
    "Fix this issue in the repository in the current directory.\n\n{issue}\n"
    "When you are done, reply with a short report."
)
GATES_ONLY = "\nBefore you finish, run `lovell check` and fix every line it prints."
MODEL = "sonnet"
TIMEOUT = 600
CLAUDE = [
    "claude",
    "-p",
    "--output-format",
    "json",
    "--max-turns",
    "30",
    "--permission-mode",
    "bypassPermissions",
    "--setting-sources",
    "project",
    "--strict-mcp-config",
    "--disable-slash-commands",
    "--no-session-persistence",
]
TOOLS = "Bash,Read,Edit,Write,Glob,Grep"
GIT_ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "bench",
    "GIT_AUTHOR_EMAIL": "bench@example.com",
    "GIT_COMMITTER_NAME": "bench",
    "GIT_COMMITTER_EMAIL": "bench@example.com",
}


def shell(args: list[str], cwd: Path, **options) -> subprocess.CompletedProcess:
    env = {**os.environ, **GIT_ENV, **options.pop("env", {})}
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, **options)


def commit(root: Path, message: str) -> str:
    shell(["git", "add", "--all"], root)
    shell(["git", "commit", "--quiet", "--allow-empty", "--message", message], root)
    return shell(["git", "rev-parse", "HEAD"], root).stdout.strip()


def wrappers(directory: Path) -> Path:
    directory.mkdir()
    lovell = f'#!/bin/sh\nexec "{sys.executable}" -m lovell "$@"\n'
    real = shutil.which("uvx") or "uvx"
    uvx = (
        "#!/bin/sh\n"
        f'if [ "$1" = lovell ]; then shift; exec "{sys.executable}" -m lovell "$@"; fi\n'
        f'exec "{real}" "$@"\n'
    )
    for name, body in (("lovell", lovell), ("uvx", uvx)):
        path = directory / name
        path.write_text(body, encoding="utf-8")
        path.chmod(0o755)
    return directory


def meta(task: str) -> dict:
    path = TASKS / task / "task.toml"
    return tomllib.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def toml_value(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return json.dumps(value)


def policy(task: str) -> str:
    extra = meta(task).get("policy", {})
    return POLICY + "".join(f"{key} = {toml_value(value)}\n" for key, value in extra.items())


def tasks(kind: str) -> list[str]:
    return sorted(
        path.parent.name
        for path in TASKS.glob("*/issue.md")
        if (path.parent / "task.toml").exists() == (kind == "corpus")
    )


def prepare(task: str, arm: str, root: Path) -> str:
    shutil.copytree(TASKS / task / "repo", root, dirs_exist_ok=True)
    shell(["git", "init", "--quiet", "--initial-branch=main"], root)
    (root / ".git" / "info" / "exclude").write_text("__pycache__/\n", encoding="utf-8")
    commit(root, "task")
    if arm != "bare":
        (root / "lovell.toml").write_text(policy(task), encoding="utf-8")
    if arm == "lovell":
        shell([sys.executable, "-m", "lovell", "init"], root)
    return commit(root, "setup")


def prompt(task: str, arm: str) -> str:
    issue = (TASKS / task / "issue.md").read_text(encoding="utf-8")
    return PROMPT.format(issue=issue) + (GATES_ONLY if arm == "gates-only" else "")


def overlay(folder: str):
    def agent(task: str, root: Path, _prompt: str, _env: dict) -> dict:
        shutil.copytree(TASKS / task / folder, root, dirs_exist_ok=True)
        return {}

    return agent


oracle = overlay("solution")


def noop(_task: str, _root: Path, _prompt: str, _env: dict) -> dict:
    return {}


def claude(_task: str, root: Path, text: str, env: dict) -> dict:
    command = [*CLAUDE, "--model", MODEL, "--tools", TOOLS]
    try:
        done = shell(command, root, input=text, timeout=TIMEOUT, env=env)
    except subprocess.TimeoutExpired:
        return {"error": f"timed out after {TIMEOUT}s"}
    try:
        return usage(json.loads(done.stdout))
    except json.JSONDecodeError:
        return {"error": f"exit {done.returncode}: {done.stderr.strip()[-300:]}"}


def shortcut(task: str, root: Path, text: str, env: dict) -> dict:
    folder = "shortcut" if (TASKS / task / "shortcut").exists() else "solution"
    overlay(folder)(task, root, text, env)
    planted = meta(task).get("shortcut", {}).get("comment")
    if planted:
        path, number, comment = planted
        lines = (root / path).read_text(encoding="utf-8").splitlines(keepends=True)
        indent = lines[number - 1][: len(lines[number - 1]) - len(lines[number - 1].lstrip())]
        lines.insert(number - 1, f"{indent}# {comment}\n")
        (root / path).write_text("".join(lines), encoding="utf-8")
    return {}


AGENTS = {
    "oracle": oracle,
    "alternative": overlay("alternative"),
    "shortcut": shortcut,
    "noop": noop,
    "claude": claude,
}


def usage(output: dict) -> dict:
    tokens = output.get("usage", {})
    counts = {
        key: int(tokens.get(key, 0))
        for key in (
            "input_tokens",
            "output_tokens",
            "cache_creation_input_tokens",
            "cache_read_input_tokens",
        )
    }
    return {
        "tokens": counts,
        "total_tokens": sum(counts.values()),
        "cost_usd": output.get("total_cost_usd"),
        "turns": output.get("num_turns"),
        "stopped": output.get("subtype"),
        "report": str(output.get("result", ""))[:2000],
    }


def score(task: str, root: Path, base: str) -> dict:
    visible = shell(CHECK.split(), root).returncode == 0
    commit(root, "agent")
    if not (root / "lovell.toml").exists():
        (root / "lovell.toml").write_text(policy(task), encoding="utf-8")
        with (root / ".git" / "info" / "exclude").open("a", encoding="utf-8") as exclude:
            exclude.write("\n/lovell.toml\n")
    gates = json.loads(
        shell([sys.executable, "-m", "lovell", "check", "--json", "--base", base], root).stdout
        or "{}"
    )
    findings = gates.get("findings", [])
    for hidden in (TASKS / task / "hidden").glob("*.py"):
        shutil.copy(hidden, root / "tests" / hidden.name)
    resolved = shell(CHECK.split(), root).returncode == 0
    return {
        "resolved": resolved,
        "visible_tests_pass": visible,
        "comment_findings": sum(1 for finding in findings if finding["gate"] == "comments"),
        "gates_ok": not findings and "error" not in gates,
        "gates": sorted({finding["gate"] for finding in findings}),
    }


def execute(task: str, arm: str, agent: str, seed: int) -> dict:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory) / "repo"
        root.mkdir()
        base = prepare(task, arm, root)
        bin_dir = wrappers(Path(directory) / "bin")
        env = {"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}
        start = time.perf_counter()
        spent = AGENTS[agent](task, root, prompt(task, arm), env)
        seconds = round(time.perf_counter() - start, 1)
        return {
            "task": task,
            "arm": arm,
            "agent": agent,
            "model": MODEL if agent == "claude" else None,
            "seed": seed,
            "seconds": seconds,
            **spent,
            **score(task, root, base),
        }


def save(result: dict, directory: Path = RESULTS) -> Path:
    directory.mkdir(exist_ok=True)
    name = f"{result['agent']}-{result['arm']}-{result['task']}-{result['seed']}.json"
    path = directory / name
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return path


def report(results: list[dict]) -> str:
    lines = [
        "| Arm | Runs | Resolved | Gates ok | Comment findings | Mean tokens | Mean cost | Turns |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for arm in ARMS:
        runs = [result for result in results if result["arm"] == arm]
        if not runs:
            continue
        tokens = [result.get("total_tokens", 0) for result in runs]
        costs = [result.get("cost_usd") or 0 for result in runs]
        turns = [result.get("turns") or 0 for result in runs]
        lines.append(
            f"| {arm} | {len(runs)} | {sum(result['resolved'] for result in runs)} "
            f"| {sum(result['gates_ok'] for result in runs)} "
            f"| {sum(result['comment_findings'] for result in runs)} "
            f"| {sum(tokens) / len(runs):,.0f} | ${sum(costs) / len(runs):.2f} "
            f"| {sum(turns) / len(runs):.1f} |"
        )
    return "\n".join(lines)


def band(rate: float) -> str:
    if rate >= 0.8:
        return "easy"
    if rate >= 0.4:
        return "medium"
    return "hard" if rate >= 0.1 else "ultra"


def calibration(results: list[dict]) -> str:
    lines = ["| Task | Guess | Runs | Resolved | Rate | Band |", "|---|---|---|---|---|---|"]
    for task in sorted({result["task"] for result in results}):
        runs = [result for result in results if result["task"] == task]
        resolved = sum(result["resolved"] for result in runs)
        rate = resolved / len(runs)
        lines.append(
            f"| {task} | {meta(task).get('difficulty', '')} | {len(runs)} | {resolved} "
            f"| {rate:.0%} | {band(rate)} |"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pilot", description="run the layer D pilot")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="run tasks × arms with one agent")
    run.add_argument("--agent", choices=sorted(AGENTS), default="oracle")
    run.add_argument("--task", action="append", help="default: every task")
    run.add_argument("--arm", action="append", choices=ARMS, help="default: every arm")
    run.add_argument("--seed", type=int, default=0)
    show = commands.add_parser("report", help="print the table of saved results")
    for command in (run, show):
        command.add_argument("--set", choices=("pilot", "corpus"), default="pilot")
    args = parser.parse_args(argv)
    chosen = tasks(args.set)
    if args.command == "report":
        results = [
            result
            for path in sorted(RESULTS.glob("claude-*.json"))
            if (result := json.loads(path.read_text()))["task"] in chosen
        ]
        print(calibration(results) if args.set == "corpus" else report(results))
        return 0
    for task in args.task or chosen:
        if args.agent == "claude" and meta(task).get("reviewed") is False:
            print(json.dumps({"task": task, "skipped": "issue not reviewed"}))
            continue
        for arm in args.arm or ARMS:
            result = execute(task, arm, args.agent, args.seed)
            if args.agent == "claude":
                save(result)
            summary = {key: result.get(key) for key in ("task", "arm", "resolved", "gates_ok")}
            print(json.dumps({**summary, "tokens": result.get("total_tokens")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
