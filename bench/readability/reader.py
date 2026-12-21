import argparse
import json
import subprocess
import sys
import tempfile
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import build
import project

HERE = Path(__file__).parent
PROMPT = HERE / "reader_prompt.md"
RESULTS = HERE / "results"
RAW = RESULTS / "raw" / "c"
ANSWER = "## Answer"
BARE = "Review this paper for clarity."
CONTEXT = (
    "The project this paper comes from is in the current directory: its README, glossary and "
    "experiment notes. Read them before the paper."
)
ARMS = ("fresh", "bare", "context")
KINDS = ("unclear_term", "two_names", "no_point")
DEGRADATIONS = ("D1", "D2", "D3", "D4", "D5")
CLEAN = ("reference", "K1", "K2", "K3")
TEXTS = (*CLEAN[:1], *DEGRADATIONS, *CLEAN[1:])
SHORTEST = 20
MODEL = "gpt-6.3-astra"
EFFORT = "low"
PRICES = {"input": 8.0, "cached_input": 0.40, "output": 40.0}
TIMEOUT = 900
CODEX = [
    "codex",
    "exec",
    "--json",
    "--sandbox",
    "read-only",
    "--skip-git-repo-check",
    "--ephemeral",
    "--ignore-user-config",
    "--ignore-rules",
    "--model",
    MODEL,
    "-c",
    f'model_reasoning_effort="{EFFORT}"',
    "-c",
    'web_search="disabled"',
]
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["findings"],
    "properties": {
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["kind", "quote", "note"],
                "properties": {
                    "kind": {"type": "string", "enum": list(KINDS)},
                    "quote": {"type": "string"},
                    "note": {"type": "string"},
                },
            },
        }
    },
}


def instructions() -> tuple[str, str]:
    text = PROMPT.read_text(encoding="utf-8")
    body, heading, answer = text.partition(ANSWER)
    return body.strip(), (heading + answer).strip()


def prompt(arm: str, paper: str) -> str:
    body, answer = instructions()
    lead = {"fresh": body, "bare": BARE, "context": body + "\n\n" + CONTEXT}[arm]
    return f"{lead}\n\n{answer}\n\n## Paper\n\n{paper}"


def parse(stdout: str) -> dict:
    message, usage = None, {}
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        item = event.get("item", {})
        if event.get("type") == "item.completed" and item.get("type") == "agent_message":
            message = item.get("text")
        if event.get("type") == "turn.completed":
            for name, value in event.get("usage", {}).items():
                usage[name] = usage.get(name, 0) + int(value)
    findings, error = findings_of(message)
    return {"message": message, "findings": findings, "error": error, "usage": usage}


def findings_of(message: str | None) -> tuple[list[dict], str | None]:
    if message is None:
        return [], "no answer"
    try:
        answer = json.loads(message[message.find("{") : message.rfind("}") + 1])
    except json.JSONDecodeError:
        return [], "answer is not JSON"
    found = answer.get("findings") if isinstance(answer, dict) else None
    if not isinstance(found, list):
        return [], "answer has no findings list"
    kept = [
        {
            "kind": item["kind"],
            "quote": str(item.get("quote", "")),
            "note": str(item.get("note", "")),
        }
        for item in found
        if isinstance(item, dict) and item.get("kind") in KINDS
    ]
    return kept, None


def cost(usage: dict) -> float:
    cached = usage.get("cached_input_tokens", 0)
    fresh = usage.get("input_tokens", 0) - cached
    spent = (
        fresh * PRICES["input"]
        + cached * PRICES["cached_input"]
        + usage.get("output_tokens", 0) * PRICES["output"]
    )
    return spent / 1_000_000


def call(arm: str, paper: str, tree: dict[str, str]) -> dict:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory) / "work"
        root.mkdir()
        schema = Path(directory) / "schema.json"
        schema.write_text(json.dumps(SCHEMA), encoding="utf-8")
        if arm == "context":
            project.write(tree, root)
        command = [*CODEX, "--cd", str(root), "--output-schema", str(schema), "-"]
        start = time.perf_counter()
        try:
            done = subprocess.run(
                command,
                cwd=root,
                input=prompt(arm, paper),
                capture_output=True,
                text=True,
                timeout=TIMEOUT,
            )
        except subprocess.TimeoutExpired:
            return {"error": f"timed out after {TIMEOUT}s", "findings": [], "usage": {}}
        result = parse(done.stdout)
        if result["error"] and done.returncode:
            result["error"] += f"; exit {done.returncode}: {done.stderr.strip()[-300:]}"
        result["seconds"] = round(time.perf_counter() - start, 1)
        return result


def matches(finding: dict, quotes: list[str]) -> bool:
    quote, note = finding.get("quote", "").lower(), finding.get("note", "").lower()
    for planted in (text.lower() for text in quotes):
        if planted in quote or planted in note:
            return True
        if len(quote) >= SHORTEST and quote in planted:
            return True
    return False


def manifest(directory: Path) -> dict[str, list[str]]:
    data = tomllib.loads((directory / "manifest.toml").read_text(encoding="utf-8"))
    return {entry["id"]: entry["quotes"] for entry in data["variant"]}


def commit() -> str:
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True)
    dirty = subprocess.run(
        ["git", "status", "--porcelain", "--", ".", ":!results"],
        cwd=HERE,
        capture_output=True,
        text=True,
    )
    return head.stdout.strip() + ("-dirty" if dirty.stdout.strip() else "")


def target(reference: str, text: str, arm: str, index: int, raw: Path = RAW) -> Path:
    return raw / reference / f"{text}-{arm}-{index}.json"


def job(build_dir: Path, reference: str, text: str, arm: str, index: int, raw: Path) -> dict:
    source = build_dir / reference
    paper = (source / f"{text}.tex").read_text(encoding="utf-8")
    tree = project.load(source)
    for _attempt in range(2):
        result = call(arm, paper, tree)
        if not result["error"]:
            break
    record = {
        "reference": reference,
        "text": text,
        "arm": arm,
        "call": index,
        "model": MODEL,
        "effort": EFFORT,
        "commit": commit(),
        "command": " ".join(["uv run python bench/readability/reader.py", *sys.argv[1:]]),
        "cost_usd": round(cost(result["usage"]), 6),
        **result,
    }
    path = target(reference, text, arm, index, raw)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return record


def records(raw: Path = RAW) -> list[dict]:
    return [json.loads(path.read_text(encoding="utf-8")) for path in sorted(raw.glob("*/*.json"))]


def mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 4) if values else None


def score(runs: list[dict], manifests: dict[str, dict[str, list[str]]]) -> dict:
    valid = [run for run in runs if not run.get("error")]
    hits, alarms = [], []
    for run in valid:
        if run["text"] in DEGRADATIONS:
            quotes = manifests[run["reference"]][run["text"]]
            hit = any(matches(finding, quotes) for finding in run["findings"])
            hits.append({**run, "hit": hit})
        elif run["text"] in CLEAN:
            alarms.append({**run, "count": len(run["findings"])})

    def recall(subset):
        return mean([float(run["hit"]) for run in subset])

    def alarm(subset):
        return mean([float(run["count"]) for run in subset])

    references = sorted({run["reference"] for run in runs})
    table = {}
    for arm in ARMS:
        arm_hits = [run for run in hits if run["arm"] == arm]
        arm_alarms = [run for run in alarms if run["arm"] == arm]
        table[arm] = {
            "calls": len([run for run in runs if run["arm"] == arm]),
            "failed": len([run for run in runs if run["arm"] == arm and run.get("error")]),
            "recall": recall(arm_hits),
            "false_alarms_per_text": alarm(arm_alarms),
            "recall_by_degradation": {
                name: recall([run for run in arm_hits if run["text"] == name])
                for name in DEGRADATIONS
            },
            "false_alarms_by_text": {
                name: alarm([run for run in arm_alarms if run["text"] == name]) for name in CLEAN
            },
            "by_reference": {
                reference: {
                    "recall": recall([run for run in arm_hits if run["reference"] == reference]),
                    "false_alarms_per_text": alarm(
                        [run for run in arm_alarms if run["reference"] == reference]
                    ),
                }
                for reference in references
            },
            "cost_usd": round(sum(run.get("cost_usd", 0) for run in runs if run["arm"] == arm), 4),
        }
    return table


def verdict(table: dict) -> dict:
    fresh, context, bare = (table[arm] for arm in ("fresh", "context", "bare"))
    if None in (fresh["recall"], context["recall"], bare["recall"]):
        return {"verdict": "incomplete"}
    margin = round(fresh["recall"] - context["recall"], 4)
    checks = {
        "fresh_recall_at_least_0.60": fresh["recall"] >= 0.60,
        "fresh_false_alarms_at_most_1": fresh["false_alarms_per_text"] <= 1,
        "fresh_beats_context_by_15_points": margin >= 0.15,
        "fresh_beats_context": fresh["recall"] > context["recall"],
        "fresh_beats_bare": fresh["recall"] > bare["recall"],
    }
    if not (checks["fresh_beats_context"] and checks["fresh_beats_bare"]):
        outcome = "refuted"
    elif all(checks.values()):
        outcome = "held"
    else:
        outcome = "not held, not refuted"
    return {"verdict": outcome, "fresh_minus_context": margin, "checks": checks}


def spending(runs: list[dict], references: int, calls: int = 3) -> dict:
    spent = sum(run.get("cost_usd", 0) for run in runs)
    full = references * len(TEXTS) * len(ARMS) * calls
    per_call = spent / len(runs) if runs else 0
    return {
        "spent_usd": round(spent, 2),
        "calls": len(runs),
        "per_call_usd": round(per_call, 4),
        "full_c_calls": full,
        "full_c_usd": round(per_call * full, 2),
    }


def percent(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.0%}"


def number(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f}"


def markdown(table: dict, outcome: dict, provenance: dict) -> str:
    lines = [
        "# Part C: the reader pass",
        "",
        f"Reader: `{MODEL}` (reasoning `{EFFORT}`) through `codex exec`. "
        f"Commit `{provenance['commit']}`.",
        "",
        f"Runs: `{provenance['run']}`. Scored: `{provenance['report']}`.",
        "",
        f"Verdict: **{outcome['verdict']}**.",
        "",
        f"Spent ${provenance['spending']['spent_usd']:.2f} over "
        f"{provenance['spending']['calls']} calls, "
        f"${provenance['spending']['per_call_usd']:.3f} per call; the full part C, "
        f"{provenance['spending']['full_c_calls']} calls, projects to "
        f"${provenance['spending']['full_c_usd']:.2f}.",
        "",
        "| Arm | Calls | Failed | Recall | False alarms per text | Cost |",
        "|---|---|---|---|---|---|",
    ]
    for arm, row in table.items():
        lines.append(
            f"| {arm} | {row['calls']} | {row['failed']} | {percent(row['recall'])} "
            f"| {number(row['false_alarms_per_text'])} | ${row['cost_usd']:.2f} |"
        )
    lines += ["", "Recall by degradation:", "", "| Arm | " + " | ".join(DEGRADATIONS) + " |"]
    lines.append("|---" * (len(DEGRADATIONS) + 1) + "|")
    for arm, row in table.items():
        cells = [percent(row["recall_by_degradation"][name]) for name in DEGRADATIONS]
        lines.append(f"| {arm} | " + " | ".join(cells) + " |")
    lines += ["", "False alarms per text:", "", "| Arm | " + " | ".join(CLEAN) + " |"]
    lines.append("|---" * (len(CLEAN) + 1) + "|")
    for arm, row in table.items():
        cells = [number(row["false_alarms_by_text"][name]) for name in CLEAN]
        lines.append(f"| {arm} | " + " | ".join(cells) + " |")
    references = sorted(next(iter(table.values()))["by_reference"])
    lines += ["", "By reference (recall / false alarms per text):", ""]
    lines.append("| Arm | " + " | ".join(references) + " |")
    lines.append("|---" * (len(references) + 1) + "|")
    for arm, row in table.items():
        cells = [
            f"{percent(row['by_reference'][name]['recall'])} / "
            f"{number(row['by_reference'][name]['false_alarms_per_text'])}"
            for name in references
        ]
        lines.append(f"| {arm} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run and score the reader pass of part C.")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="call the reader on texts × arms")
    run.add_argument("--reference", action="append", help="default: every built reference")
    run.add_argument("--text", action="append", choices=TEXTS, help="default: every text")
    run.add_argument("--arm", action="append", choices=ARMS, help="default: every arm")
    run.add_argument("--calls", type=int, default=3)
    run.add_argument("--jobs", type=int, default=4)
    show = commands.add_parser("report", help="score the saved calls")
    show.add_argument("--run", default="", help="the run command to cite")
    show.add_argument("--name", default="c")
    for command in (run, show):
        command.add_argument("--build", type=Path, default=build.BUILD)
        command.add_argument("--raw", type=Path, default=RAW)
    args = parser.parse_args(argv)
    if args.command == "report":
        runs = records(args.raw)
        manifests = {name: manifest(args.build / name) for name in {r["reference"] for r in runs}}
        table = score(runs, manifests)
        outcome = verdict(table)
        provenance = {
            "commit": ", ".join(sorted({run["commit"] for run in runs})),
            "run": args.run,
            "report": " ".join(["uv run python bench/readability/reader.py", *sys.argv[1:]]),
            "spending": spending(runs, len(build.discover(args.build))),
        }
        RESULTS.mkdir(exist_ok=True)
        data = {**provenance, "model": MODEL, "effort": EFFORT, **outcome, "arms": table}
        (RESULTS / f"{args.name}.json").write_text(json.dumps(data, indent=1) + "\n")
        (RESULTS / f"{args.name}.md").write_text(markdown(table, outcome, provenance))
        print(
            json.dumps(
                {arm: (row["recall"], row["false_alarms_per_text"]) for arm, row in table.items()}
            )
        )
        return 0
    references = args.reference or [path.name for path in build.discover(args.build)]
    pending = [
        (reference, text, arm, index)
        for reference in references
        for text in args.text or TEXTS
        for arm in args.arm or ARMS
        for index in range(args.calls)
        if not target(reference, text, arm, index, args.raw).exists()
    ]
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(job, args.build, *item, args.raw) for item in pending]
        for future in futures:
            record = future.result()
            print(
                json.dumps(
                    {
                        key: record.get(key)
                        for key in ("reference", "text", "arm", "call", "error", "cost_usd")
                    }
                    | {"findings": len(record["findings"])}
                ),
                flush=True,
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
