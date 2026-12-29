import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
import tomllib
from importlib import resources
from pathlib import Path

from lovell import diff, review

HERE = Path(__file__).parent
CASES = HERE / "cases.toml"
PROMPT = HERE / "prompt.md"
RESULTS = HERE / "results"
PLANTED = RESULTS / "planted.jsonl"
MODEL = "gpt-6.3-astra"
ARMS = {
    "today": {"prompt": "shipped", "effort": None},
    "read": {"prompt": "new", "effort": None},
    "high": {"prompt": "shipped", "effort": "high"},
}
CODEX = [
    "codex",
    "exec",
    "-p",
    "lovell",
    "-c",
    'default_permissions="lovell"',
    "--model",
    MODEL,
    "--web-search",
    "disabled",
    "--json",
]
SEED = 20261229
TIMEOUT = 1200
SHORTEST = 8
READ = 0.95
OPENED = re.compile(r"^opened:.*$", re.MULTILINE)
GIT_ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    **{f"GIT_{role}_NAME": "bench" for role in ("AUTHOR", "COMMITTER")},
    **{f"GIT_{role}_EMAIL": "bench@example.com" for role in ("AUTHOR", "COMMITTER")},
}


class BenchError(Exception):
    pass


def git(root: Path, *args: str) -> str:
    env = {**os.environ, **GIT_ENV}
    done = subprocess.run(["git", *args], cwd=root, env=env, capture_output=True, text=True)
    if done.returncode:
        raise BenchError(f"git {' '.join(args)}: {done.stderr.strip()}")
    return done.stdout


def commit(root: Path, message: str) -> None:
    git(root, "add", "--all", "--force")
    git(root, "commit", "--quiet", "--allow-empty", "--message", message)


def swap(files: dict[str, str], change: dict) -> None:
    text = files[change["path"]]
    if text.count(change["old"]) != 1:
        raise BenchError(f"{change['path']}: {change['old']!r} is not there exactly once")
    files[change["path"]] = text.replace(change["old"], change["new"])


def load(path: Path = CASES) -> dict[str, dict]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    cases = {case["id"]: case for case in data["case"]}
    for case in cases.values():
        twin = cases.get(case.get("twin"), case)
        base = dict(data["project"])
        for change in case.get("before", []):
            swap(base, change)
        head = dict(base)
        for change in twin["change"]:
            swap(head, change)
        case.update(base=base, head=head, probe=twin["probe"])
    return cases


def write(root: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")


def checkout(case: dict, root: Path) -> None:
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    git(root, "init", "--quiet", "--initial-branch=main")
    write(root, case["base"])
    commit(root, "base")
    git(root, "switch", "--quiet", "--create", "work")
    write(root, case["head"])
    commit(root, "change")


def site_line(case: dict) -> int:
    lines = case["head"][case["site"]["path"]].splitlines()
    [number] = [n for n, line in enumerate(lines, 1) if line.strip() == case["site"]["line"]]
    return number


def patch_of(root: Path) -> str:
    return review.unified_diff(root, diff.read(root, "main"))


def prompt_for(root: Path, patch: str, arm: str) -> str:
    prompt = review.build_prompt(root, patch, "paper/claims.toml")
    if ARMS[arm]["prompt"] == "shipped":
        return prompt
    shipped = resources.files("lovell").joinpath("review_prompt.md").read_text("utf-8")
    return PROMPT.read_text(encoding="utf-8") + prompt.removeprefix(shipped)


def command(arm: str) -> list[str]:
    effort = ARMS[arm]["effort"]
    return [*CODEX, *(["--effort", effort] if effort else [])]


def events(text: str) -> list[dict]:
    parsed = []
    for line in text.splitlines():
        try:
            parsed.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return [event for event in parsed if isinstance(event, dict)]


def texts(value: object) -> str:
    if isinstance(value, str):
        try:
            wrapped = json.loads(value)
        except json.JSONDecodeError:
            return value
        return (
            texts(wrapped["output"]) if isinstance(wrapped, dict) and "output" in wrapped else value
        )
    if isinstance(value, list):
        return "\n".join(texts(item) for item in value)
    return texts(value.get("text", "")) if isinstance(value, dict) else ""


def read_log(text: str) -> dict:
    log = {"commands": [], "outputs": [], "tokens": {}, "plan": {}, "model": None, "cli": None}
    for event in events(text):
        payload = event.get("payload") or {}
        kind, item = payload.get("type"), payload.get("item") or {}
        if event.get("type") == "session_meta":
            log["cli"] = payload.get("cli_version")
        if event.get("type") == "turn_context":
            log["model"] = payload.get("model")
            log["effort"] = payload.get("effort")
        if kind == "item_completed" and item.get("type") == "CommandExecution":
            log["commands"].append(" ".join(item.get("command") or []))
        if kind in ("custom_tool_call_output", "function_call_output"):
            log["outputs"].append(texts(payload.get("output")))
        if kind == "token_count":
            log["tokens"] = (payload.get("info") or {}).get("total_token_usage") or log["tokens"]
            limits = payload.get("rate_limits") or {}
            for name, window in (("window", "primary"), ("week", "secondary")):
                if limits.get(window):
                    log["plan"][name] = limits[window]["used_percent"]
            log["plan"]["reached"] = limits.get("rate_limit_reached_type")
    return log


def exposure(files: dict[str, str], patch: str, log: dict) -> dict:
    seen, ran = "\n".join(log["outputs"]), "\n".join(log["commands"])
    opened, full = [], []
    for path, text in files.items():
        lines = {line.strip() for line in text.splitlines() if len(line.strip()) >= SHORTEST}
        found = {line for line in lines if line in seen}
        share = len(found) / len(lines) if lines else 0
        beyond = any(line not in patch for line in found)
        if beyond and (path in ran or share >= READ):
            opened.append(path)
            if share >= READ:
                full.append(path)
    return {"opened": sorted(opened), "full": sorted(full)}


def texts_in(root: Path) -> dict[str, str]:
    paths = [Path(name) for name in git(root, "ls-files", "-z").split("\0") if name]
    return {
        str(path): (root / path).read_text(encoding="utf-8", errors="replace")
        for path in paths
        if (root / path).is_file() and not (root / path).is_symlink()
    }


def ask_codex(root: Path, prompt: str, arm: str, logs: Path) -> dict:
    start = time.perf_counter()
    try:
        done = subprocess.run(
            command(arm), cwd=root, input=prompt, capture_output=True, text=True, timeout=TIMEOUT
        )
    except subprocess.TimeoutExpired:
        return {"answer": "", "failure": f"timed out after {TIMEOUT}s", "log": read_log("")}
    answer, thread = "", None
    for event in events(done.stdout):
        thread = event.get("thread_id") or thread
        item = event.get("item") or {}
        if event.get("type") == "item.completed" and item.get("type") == "agent_message":
            answer = item.get("text") or ""
    found = sorted(logs.glob(f"**/*{thread}.jsonl")) if thread else []
    if not found:
        raise BenchError(f"no Codex log for thread {thread}: {done.stderr.strip()[-300:]}")
    return {
        "answer": answer,
        "failure": f"exit {done.returncode}" if done.returncode else None,
        "seconds": round(time.perf_counter() - start, 1),
        "log": read_log(found[-1].read_text(encoding="utf-8")),
    }


def findings_in(answer: str) -> tuple[list[dict], str | None]:
    try:
        found = review.parse(OPENED.sub("", answer))
    except review.ReviewError as error:
        return [], str(error).splitlines()[0]
    return [
        {
            "path": finding.path,
            "line": finding.line,
            "text": "\n".join(filter(None, [finding.cause, finding.fix, finding.detail])),
        }
        for finding in found
    ], None


def lovell_commit() -> str:
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True)
    return head.stdout.strip()


def one(root: Path, arm: str, logs: Path) -> dict:
    patch = patch_of(root)
    result = ask_codex(root, prompt_for(root, patch, arm), arm, logs)
    log = result["log"]
    failure = result["failure"]
    findings, unread = ([], None) if failure else findings_in(result["answer"])
    return {
        "arm": arm,
        "commit": lovell_commit(),
        "cli": log["cli"],
        "model": log["model"],
        "effort": log.get("effort"),
        "findings": findings,
        "claimed": next(iter(OPENED.findall(result["answer"])), None),
        "error": failure or unread,
        "commands": len(log["commands"]),
        **exposure(texts_in(root), patch, log),
        "outputs": log["outputs"],
        "tokens": log["tokens"],
        "plan": log["plan"],
        "seconds": result.get("seconds"),
    }


def order(cases: list[str], repeats: int, arms: list[str], seed: int = SEED) -> list[tuple]:
    queue = []
    for repeat in range(repeats):
        block = [(case, arm, repeat) for case in cases for arm in arms]
        random.Random(seed + repeat).shuffle(block)
        queue += block
    return queue


def records(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def append(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, ensure_ascii=False) + "\n")


def spent(plan: dict, week: float, window: float) -> str | None:
    if plan.get("reached"):
        return f"Codex reports the limit {plan['reached']}"
    if "week" not in plan or "window" not in plan:
        return "the log does not say how much of the plan is used"
    if plan["week"] >= week:
        return f"the week is at {plan['week']}%, the stop is {week}%"
    if plan["window"] >= window:
        return f"the 5-hour window is at {plan['window']}%, the stop is {window}%"
    return None


def drive(queue: list[tuple], out: Path, prepare, args: argparse.Namespace) -> int:
    done = {(row["case"], row["arm"], row["repeat"]) for row in records(out)}
    for case, arm, repeat in (item for item in queue if item not in done):
        root = args.work / "checkout"
        extra = prepare(case, root)
        row = {"case": case, "repeat": repeat, **one(root, arm, args.logs)}
        outputs = "\n".join(row.pop("outputs"))
        row["saw_error"] = extra in outputs if extra else None
        append(out, row)
        brief = {key: row[key] for key in ("case", "arm", "repeat", "error", "opened", "plan")}
        print(json.dumps(brief | {"findings": len(row["findings"])}), flush=True)
        if reason := spent(row["plan"], args.week, args.window):
            print(f"stopped: {reason}", flush=True)
            return 3
    return 0


def options(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    logs = os.environ.get("LOVELL_BENCH_CODEX_LOGS", "~/.codex/sessions")
    parser.add_argument("--arm", action="append", choices=ARMS, help="default: every arm")
    parser.add_argument("--logs", type=lambda text: Path(text).expanduser(), default=logs)
    parser.add_argument("--work", type=Path, default=Path("/tmp/lovell-review"))
    parser.add_argument("--week", type=float, required=True, help="stop at this weekly percent")
    parser.add_argument("--window", type=float, default=70, help="stop at this 5-hour percent")
    parser.add_argument("--out", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = options(argparse.ArgumentParser(description="Review the planted cases with Codex."))
    parser.add_argument("--case", action="append", help="default: every case")
    parser.add_argument("--repeats", type=int, default=2)
    args = parser.parse_args(argv)
    cases = load()

    def prepare(name: str, root: Path) -> str | None:
        checkout(cases[name], root)
        return cases[name]["site"]["line"] if "site" in cases[name] else None

    queue = order(args.case or list(cases), args.repeats, args.arm or list(ARMS))
    return drive(queue, args.out or PLANTED, prepare, args)


if __name__ == "__main__":
    sys.exit(main())
