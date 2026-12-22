import argparse
import json
import re
import subprocess
import sys
import tempfile
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import build

HERE = Path(__file__).parent
RESULTS = HERE / "results"
RAW = RESULTS / "raw" / "v"
MODEL = "claude-haiku-5-5"
TIMEOUT = 300
WORKERS = 6
BUDGET = 8.0
CALLS = 3
TOLERANCE = 0.01
DEGRADATIONS = ("D1", "D2", "D3", "D4", "D5")
DECOYS = ("K1", "K2", "K3")
TEXTS = ("reference", *DEGRADATIONS, *DECOYS)
LEAD = ("reference", "D4")
READER = [
    "claude",
    "-p",
    "--output-format",
    "json",
    "--tools",
    "",
    "--setting-sources",
    "",
    "--strict-mcp-config",
    "--disable-slash-commands",
    "--no-session-persistence",
    "--system-prompt",
    "You answer questions about research texts.",
]
REPLY = (
    "Reply with only a JSON object that maps each question id to a short answer, "
    'and nothing else. Answer "unknown" when {unknown}.'
)
READ = (
    "Read the text below, then answer the questions about it. "
    + REPLY.format(unknown="the text does not say")
    + "\n\n<text>\n{text}</text>\n\nQuestions:\n{questions}"
)
CLOSED = (
    "Answer the questions below about a research paper you cannot see. "
    + REPLY.format(unknown="you do not know")
    + "\n\nQuestions:\n{questions}"
)
NUMBER = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?")
THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")
COMMAND = re.compile(r"\\[A-Za-z]+\*?|\\.")


def numbers(answer: str) -> list[float]:
    text = THOUSANDS.sub("", answer.replace("\\pm", " ").replace("±", " "))
    return [float(found) for found in NUMBER.findall(text.replace("−", "-"))]


def normalize(text: str) -> str:
    text = COMMAND.sub(" ", text.lower())
    return " ".join(re.sub(r"[\W_]+", " ", text).split())


def right(question: dict, answer) -> bool:
    if not isinstance(answer, str | int | float) or isinstance(answer, bool):
        return False
    answer = str(answer)
    if "number" in question:
        target = float(question["number"])
        return any(abs(found - target) <= TOLERANCE * abs(target) for found in numbers(answer))
    said = f" {normalize(answer)} "
    forms = [normalize(form) for form in question.get("answer", [])]
    return any(form and f" {form} " in said for form in forms)


def lead(text: str) -> str:
    blocks = [
        build.paragraph(build.sentences(block.text)[:1]) if block.kind == "paragraph" else block
        for block in build.parse(text)
    ]
    return build.render(blocks)


def questions(key: list[dict]) -> str:
    return "".join(f"{question['id']}: {question['text']}\n" for question in key)


def prompt(mode: str, text: str, key: list[dict]) -> str:
    if mode == "closed":
        return CLOSED.format(questions=questions(key))
    body = lead(text) if mode == "lead" else text
    return READ.format(text=body, questions=questions(key))


def answers(reply: str) -> dict:
    start, end = reply.find("{"), reply.rfind("}")
    if start < 0 or end < start:
        return {}
    try:
        found = json.loads(reply[start : end + 1])
    except json.JSONDecodeError:
        return {}
    return found if isinstance(found, dict) else {}


def ask(text: str, model: str = MODEL) -> dict:
    with tempfile.TemporaryDirectory() as directory:
        try:
            done = subprocess.run(
                [*READER, "--model", model],
                cwd=directory,
                input=text,
                capture_output=True,
                text=True,
                timeout=TIMEOUT,
            )
        except subprocess.TimeoutExpired:
            return {"error": f"timed out after {TIMEOUT}s"}
    try:
        output = json.loads(done.stdout)
    except json.JSONDecodeError:
        return {"error": f"exit {done.returncode}: {done.stderr.strip()[-300:]}"}
    return {
        "reply": str(output.get("result", "")),
        "cost_usd": output.get("total_cost_usd") or 0,
        "error": output.get("subtype") if output.get("is_error") else None,
    }


def load(reference: str, build_dir: Path) -> tuple[dict[str, str], list[dict]]:
    folder = build_dir / reference
    key = tomllib.loads((folder / "key.toml").read_text(encoding="utf-8"))["question"]
    texts = {name: (folder / f"{name}.tex").read_text(encoding="utf-8") for name in TEXTS}
    return texts, key


def path(reference: str, mode: str, variant: str, call: int) -> Path:
    return RAW / reference / f"{mode}-{variant}-{call}.json"


def answered(reference: str, mode: str, variant: str, call: int, text: str, key: list) -> dict:
    target = path(reference, mode, variant, call)
    if target.exists():
        return json.loads(target.read_text(encoding="utf-8"))
    spent = ask(prompt(mode, text, key))
    found = answers(spent.get("reply", ""))
    record = {
        "reference": reference,
        "mode": mode,
        "variant": variant,
        "call": call,
        "model": MODEL,
        **spent,
        "answers": found,
        "right": {question["id"]: right(question, found.get(question["id"])) for question in key},
    }
    if record.get("error") is None and "reply" in spent:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    return record


def jobs(calls: int) -> list[tuple[str, str, int]]:
    return (
        [("closed", "none", call) for call in range(CALLS)]
        + [("full", name, call) for name in TEXTS for call in range(calls)]
        + [("lead", name, call) for name in LEAD for call in range(calls)]
    )


def collect(references: list[str], calls: int, build_dir: Path) -> list[dict]:
    loaded = {reference: load(reference, build_dir) for reference in references}
    work = [
        (reference, mode, variant, call)
        for reference in references
        for mode, variant, call in jobs(calls)
    ]

    def one(job: tuple[str, str, str, int]) -> dict:
        reference, mode, variant, call = job
        texts, key = loaded[reference]
        return answered(reference, mode, variant, call, texts.get(variant, ""), key)

    with ThreadPoolExecutor(WORKERS) as pool:
        return list(pool.map(one, work))


def kept(records: list[dict], key: list[dict]) -> tuple[list[str], list[str]]:
    closed = [record for record in records if record["mode"] == "closed"]
    dropped = [
        question["id"]
        for question in key
        if sum(record["right"].get(question["id"], False) for record in closed) * 3
        >= 2 * len(closed)
    ]
    return [question["id"] for question in key if question["id"] not in dropped], dropped


def score(record: dict, ids: list[str]) -> float | None:
    return sum(record["right"].get(name, False) for name in ids) / len(ids) if ids else None


def mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def usable(record: dict) -> bool:
    return record.get("error") is None and "reply" in record


def summarize(records: list[dict], key: list[dict]) -> dict:
    failed = sum(not usable(record) for record in records)
    records = [record for record in records if usable(record)]
    ids, dropped = kept(records, key)

    def scores(mode: str, variant: str) -> list[float]:
        found = [
            score(record, ids)
            for record in records
            if record["mode"] == mode and record["variant"] == variant
        ]
        return [value for value in found if value is not None]

    base = mean(scores("full", "reference"))
    variants = {}
    for name in TEXTS[1:]:
        value = mean(scores("full", name))
        difference = None if value is None or base is None else value - base
        entry = {"score": value, "calls": scores("full", name), "difference": difference}
        if name in DEGRADATIONS:
            entry["lower"] = difference is not None and difference < 0
        else:
            entry["within"] = difference is not None and abs(difference) * len(ids) <= 1 + 1e-9
        variants[name] = entry
    return {
        "kept": ids,
        "dropped": dropped,
        "reference": {"score": base, "calls": scores("full", "reference")},
        "variants": variants,
        "lead": {name: mean(scores("lead", name)) for name in LEAD},
        "failed_calls": failed,
        "cost_usd": sum(record.get("cost_usd") or 0 for record in records),
    }


def verdict(per: dict[str, dict]) -> dict:
    pairs = [entry["variants"][name]["lower"] for entry in per.values() for name in DEGRADATIONS]
    decoys = [entry["variants"][name]["within"] for entry in per.values() for name in DECOYS]
    ordered = sum(pairs) / len(pairs) if pairs else 0.0
    return {
        "ordered": sum(pairs),
        "pairs": len(pairs),
        "ordered_fraction": ordered,
        "decoys_within": sum(decoys),
        "decoys": len(decoys),
        "held": ordered >= 0.8 and all(decoys),
    }


def projection(records: list[dict], references: int) -> dict:
    spent = sum(record.get("cost_usd") or 0 for record in records)
    per_mode = {}
    for mode in ("closed", "full", "lead"):
        costs = [record.get("cost_usd") or 0 for record in records if record["mode"] == mode]
        per_mode[mode] = mean(costs) or 0.0
    counts = {"closed": CALLS, "full": len(TEXTS) * CALLS, "lead": len(LEAD) * CALLS}
    total = references * sum(per_mode[mode] * counts[mode] for mode in counts)
    return {"pilot_usd": spent, "mean_call_usd": per_mode, "projected_usd": total}


def revision() -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True
    ).stdout.strip()


def percent(value: float | None) -> str:
    return "–" if value is None else f"{value:.0%}"


def signed(value: float | None, questions: int) -> str:
    return "–" if value is None else f"{value * questions:+.1f}"


def table(per: dict[str, dict]) -> str:
    lines = [
        "| Reference | Kept | Ref | " + " | ".join(TEXTS[1:]) + " | Lead ref | Lead D4 |",
        "|---" * (len(TEXTS) + 4) + "|",
    ]
    for reference, entry in per.items():
        size = len(entry["kept"])
        cells = []
        for name in TEXTS[1:]:
            variant = entry["variants"][name]
            mark = "✓" if variant.get("lower", variant.get("within")) else "✗"
            cells.append(
                f"{percent(variant['score'])} ({signed(variant['difference'], size)}) {mark}"
            )
        lead_cells = [percent(entry["lead"][name]) for name in LEAD]
        lines.append(
            f"| {reference} | {size}/{size + len(entry['dropped'])} "
            f"| {percent(entry['reference']['score'])} | " + " | ".join(cells + lead_cells) + " |"
        )
    return "\n".join(lines)


def report(result: dict) -> str:
    held = result["verdict"]
    return (
        "# Part V: the weak-reader quiz\n\n"
        f"Commit `{result['commit']}`, command `{result['command']}`, "
        f"reader `{result['model']}`, {result['calls']} calls each, "
        f"${result['cost_usd']:.2f} spent.\n\n"
        "Scores are the share of kept questions answered right, mean of the calls. "
        "In brackets: the difference to the reference, in questions. "
        "✓ means a degradation scored lower, or a decoy stayed within 1 question.\n\n"
        + table(result["references"])
        + "\n\n"
        f"Degraded below reference: {held['ordered']}/{held['pairs']} "
        f"({held['ordered_fraction']:.0%}, needs 80%). "
        f"Decoys within 1 question: {held['decoys_within']}/{held['decoys']} (needs all). "
        f"Prediction V **{'held' if held['held'] else 'refuted'}**.\n"
    )


def keys(references: list[str], build_dir: Path) -> dict[str, list[dict]]:
    return {reference: load(reference, build_dir)[1] for reference in references}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="quiz", description="run the part V quiz")
    commands = parser.add_subparsers(dest="command", required=True)
    pilot = commands.add_parser("pilot", help="one reference, one call per text")
    pilot.add_argument("--reference", required=True)
    commands.add_parser("run", help="every reference, three calls per text")
    for command in commands.choices.values():
        command.add_argument("--build", type=Path, default=build.BUILD)
    args = parser.parse_args(argv)
    references = [directory.name for directory in build.discover()]
    words = sys.argv[1:] if argv is None else argv
    command = "uv run python bench/readability/quiz.py " + " ".join(words)
    if args.command == "pilot":
        records = collect([args.reference], 1, args.build)
        key = keys([args.reference], args.build)[args.reference]
        result = {
            "commit": revision(),
            "command": command,
            "model": MODEL,
            "reference": args.reference,
            **projection(records, len(references)),
            "summary": summarize(records, key),
        }
        RESULTS.mkdir(exist_ok=True)
        (RESULTS / "v-pilot.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps({name: result[name] for name in ("pilot_usd", "projected_usd")}))
        return 0
    pilot_file = RESULTS / "v-pilot.json"
    if not pilot_file.exists():
        print("error: run the pilot first", file=sys.stderr)
        return 1
    projected = json.loads(pilot_file.read_text())["projected_usd"]
    if projected > BUDGET:
        print(f"error: the pilot projects ${projected:.2f}, above ${BUDGET:.2f}", file=sys.stderr)
        return 1
    records = collect(references, CALLS, args.build)
    per = {
        reference: summarize(
            [record for record in records if record["reference"] == reference],
            key,
        )
        for reference, key in keys(references, args.build).items()
    }
    result = {
        "commit": revision(),
        "command": command,
        "model": MODEL,
        "calls": CALLS,
        "cost_usd": sum(record.get("cost_usd") or 0 for record in records),
        "references": per,
        "verdict": verdict(per),
    }
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "v.json").write_text(json.dumps(result, indent=1) + "\n")
    (RESULTS / "v.md").write_text(report(result))
    print(json.dumps(result["verdict"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
