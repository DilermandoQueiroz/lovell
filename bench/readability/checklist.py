import argparse
import hashlib
import json
import random
import re
import sys
import tomllib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path
from threading import Lock

import build
import quiz
import reader

RESULTS = Path(__file__).parent / "results"
RAW = RESULTS / "raw" / "checklist"
PILOT = "checklist-pilot.json"
WEAK = "claude-haiku-5-5"
MODELS = (WEAK, "claude-sonnet-5-5")
CALLS = 3
WORKERS = 6
BUDGET = 5.0
SHORTEST = 3
MOST_NUMBERS = 6
LISTED = 10
CAPTION = re.compile(r"Figure \d+:")
SOURCES = {"L": "D4", "O": "D6", "N": "D5"}
FLAGS = {"L": ("lead", "no"), "O": ("topics", "several")}
CHOICES = {"lead": ("yes", "no"), "topics": ("one", "several")}
BARS = {"L": (0.8, 0.1), "O": (0.8, 0.1), "N": (1.0, 0.05)}
NAMES = {"L": "Lead", "O": "One idea", "N": "Numbers"}
PROMPT = (
    "Read the paragraph below, taken from a research paper, then answer two questions about it.\n"
    "\n"
    "lead: does the first sentence state the main point that the rest supports? "
    'Answer "yes" or "no".\n'
    "topics: does the paragraph make one main point, or cover separate topics? "
    'Answer "one" or "several".\n'
    "\n"
    'Reply with only a JSON object of the form {{"lead": "yes"|"no", "topics": "one"|"several"}}, '
    "and nothing else.\n"
    "\n"
    "<paragraph>\n{text}\n</paragraph>"
)
LOCK = Lock()


@dataclass(frozen=True)
class Case:
    reference: str
    kind: str
    index: int
    text: str

    @property
    def id(self) -> str:
        return f"{self.reference}/{self.kind}/{self.index}"


def eligible(text: str) -> list[str]:
    return [
        block.text
        for block in build.parse(text)
        if block.kind == "paragraph"
        and len(build.sentences(block.text)) >= SHORTEST
        and not CAPTION.match(block.text)
    ]


def number_count(text: str) -> int:
    return len(quiz.numbers(text))


def positives(files: dict[str, str]) -> dict[str, list[str]]:
    manifest = tomllib.loads(files["manifest.toml"])["variant"]
    quotes = {entry["id"]: entry["quotes"] for entry in manifest}
    found = {}
    for check, variant in SOURCES.items():
        texts = [b.text for b in build.parse(files[f"{variant}.tex"]) if b.kind == "paragraph"]
        found[check] = []
        for quote in quotes[variant]:
            matches = [
                text
                for text in texts
                if (text != quote and text.endswith(f" {quote}") if check == "L" else text == quote)
            ]
            if len(matches) != 1:
                raise build.BuildError(f"{variant}: {len(matches)} paragraphs match {quote[:60]!r}")
            found[check] += matches
    return found


def cases(reference: str, files: dict[str, str]) -> list[Case]:
    groups = {"reference": eligible(files["reference.tex"]), **positives(files)}
    return [
        Case(reference, kind, index, text)
        for kind, texts in groups.items()
        for index, text in enumerate(texts)
    ]


def asked(found: list[Case]) -> list[Case]:
    return [case for case in found if case.kind != "N"]


def parsed(reply: str) -> dict[str, str | None]:
    found = quiz.answers(reply)
    said = {name: str(found.get(name, "")).strip().lower() for name in CHOICES}
    return {name: said[name] if said[name] in CHOICES[name] else None for name in CHOICES}


def majority(votes: list[str | None]) -> str | None:
    answer, times = Counter(votes).most_common(1)[0] if votes else (None, 0)
    return answer if times * 2 > len(votes) else None


def digest(prompt: str) -> str:
    return hashlib.sha256(prompt.encode()).hexdigest()


def key(record: dict) -> tuple[str, str, int, str]:
    return record["case"], record["model"], record["call"], record["prompt_sha256"]


def stored(raw: Path) -> dict[tuple, dict]:
    return {
        key(record): record
        for path in sorted(raw.glob("*.jsonl"))
        for record in map(json.loads, path.read_text(encoding="utf-8").splitlines())
    }


def answered(
    case: Case, model: str, call: int, known: dict, commit: str, raw: Path, template: str, parse
) -> dict:
    prompt = template.format(text=case.text)
    record = {"case": case.id, "model": model, "call": call, "prompt_sha256": digest(prompt)}
    if key(record) in known:
        return known[key(record)]
    record |= {"commit": commit, **quiz.ask(prompt, model)}
    record["answers"] = parse(record.get("reply", ""))
    if quiz.usable(record):
        with LOCK:
            raw.mkdir(parents=True, exist_ok=True)
            with (raw / f"{case.reference}-{model}.jsonl").open("a", encoding="utf-8") as file:
                file.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def collect(
    found: list[Case],
    calls: int,
    commit: str,
    raw: Path,
    template: str = PROMPT,
    parse=parsed,
    models: tuple[str, ...] = MODELS,
) -> list[dict]:
    known = stored(raw)
    work = [
        (case, model, call) for case in asked(found) for model in models for call in range(calls)
    ]
    with ThreadPoolExecutor(WORKERS) as pool:
        return list(pool.map(lambda job: answered(*job, known, commit, raw, template, parse), work))


def votes(records: list[dict]) -> dict[tuple[str, str, str], str | None]:
    grouped: dict[tuple[str, str, str], list] = {}
    for record in records:
        for name, answer in record["answers"].items():
            grouped.setdefault((record["case"], record["model"], name), []).append(answer)
    return {spot: majority(answers) for spot, answers in grouped.items()}


def flags(check: str, case: Case, model: str, decided: dict) -> bool:
    if check == "N":
        return number_count(case.text) > MOST_NUMBERS
    name, bad = FLAGS[check]
    return decided.get((case.id, model, name)) == bad


def rates(check: str, found: list[Case], model: str, decided: dict) -> dict:
    planted = [flags(check, case, model, decided) for case in found if case.kind == check]
    clean = [flags(check, case, model, decided) for case in found if case.kind == "reference"]
    return {
        "caught": sum(planted),
        "positives": len(planted),
        "recall": quiz.mean(planted),
        "false_alarms": sum(clean),
        "negatives": len(clean),
        "false_alarm_rate": quiz.mean(clean),
    }


def undecided(check: str, found: list[Case], model: str, decided: dict) -> int:
    return sum(
        decided.get((case.id, model, FLAGS[check][0])) is None
        for case in found
        if case.kind in (check, "reference")
    )


def holds(check: str, total: dict) -> bool:
    recall, alarm = BARS[check]
    return total["recall"] >= recall and total["false_alarm_rate"] <= alarm


def score(found: list[Case], records: list[dict]) -> dict:
    decided = votes(records)
    references = list(dict.fromkeys(case.reference for case in found))
    result = {}
    for check in SOURCES:
        readers = {}
        for model in MODELS if check in FLAGS else ("code",):
            total = rates(check, found, model, decided)
            if check in FLAGS:
                total["undecided"] = undecided(check, found, model, decided)
            readers[model] = {
                "total": total,
                "references": {
                    name: rates(
                        check, [case for case in found if case.reference == name], model, decided
                    )
                    for name in references
                },
            }
        judge = WEAK if check in FLAGS else "code"
        flagged = [
            case
            for case in found
            if case.kind == "reference" and flags(check, case, judge, decided)
        ]
        listed = sorted(random.Random(0).sample(range(len(flagged)), min(LISTED, len(flagged))))
        result[check] = {
            "readers": readers,
            "held": holds(check, readers[judge]["total"]),
            "missed": [
                case.id
                for case in found
                if case.kind == check and not flags(check, case, judge, decided)
            ],
            "to_label": [asdict(flagged[index]) for index in listed],
        }
    return result


def projection(records: list[dict], total_cases: int) -> dict:
    per_model = {
        model: quiz.mean([record["cost_usd"] for record in records if record["model"] == model])
        for model in MODELS
    }
    return {
        "pilot_usd": sum(record["cost_usd"] for record in records),
        "pilot_calls": len(records),
        "unreadable_replies": sum(None in record["answers"].values() for record in records),
        "mean_call_usd": per_model,
        "full_calls": total_cases * CALLS * len(MODELS),
        "projected_usd": sum(per_model.values()) * total_cases * CALLS,
    }


def share(part: int, whole: int) -> str:
    return f"{part}/{whole} ({quiz.percent(part / whole if whole else None)})"


def report(result: dict) -> str:
    lines = [
        "# The paragraph checklist",
        "",
        f"Commit `{result['commit']}`, command `{result['command']}`, "
        f"{result['calls']} calls per paragraph and model, ${result['cost_usd']:.2f} spent.",
        "",
        "Recall is over the planted paragraphs, the false alarm rate over every eligible "
        f"paragraph of the references. The verdict is judged on `{WEAK}`; N is counted by code.",
        "",
        "| Check | Reader | Recall | False alarms | Undecided | Verdict |",
        "|---|---|---|---|---|---|",
    ]
    for check, entry in result["checks"].items():
        for model, scores in entry["readers"].items():
            total = scores["total"]
            verdict = "held" if entry["held"] else "refuted"
            lines.append(
                f"| {check} | {model} | {share(total['caught'], total['positives'])} "
                f"| {share(total['false_alarms'], total['negatives'])} "
                f"| {total.get('undecided', '–')} "
                f"| {f'**{verdict}**' if model in (WEAK, 'code') else '–'} |"
            )
    lines += [
        "",
        "## Per reference",
        "",
        "| Check | Reader | Reference | Recall | False alarms |",
        "|---|---|---|---|---|",
    ]
    for check, entry in result["checks"].items():
        for model, scores in entry["readers"].items():
            for name, row in scores["references"].items():
                lines.append(
                    f"| {check} | {model} | {name} | {share(row['caught'], row['positives'])} "
                    f"| {share(row['false_alarms'], row['negatives'])} |"
                )
    lines += [
        "",
        "## Flagged reference paragraphs to label",
        "",
        f"Up to {LISTED} per check, drawn at random with seed 0 from all that were flagged. "
        "The full texts are in `checklist.json`.",
    ]
    for check, entry in result["checks"].items():
        lines += ["", f"### {check}: {NAMES[check]}", ""]
        for case in entry["to_label"]:
            start = " ".join(case["text"].split()[:15])
            lines.append(f"- `{case['reference']}` paragraph {case['index']}: {start} …")
    return "\n".join(lines) + "\n"


def write(name: str, content: str) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / name).write_text(content, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="checklist", description="run the paragraph checklist")
    commands = parser.add_subparsers(dest="command", required=True)
    references = [directory.name for directory in build.discover()]
    pilot = commands.add_parser("pilot", help="one reference, one call per paragraph and model")
    pilot.add_argument("--reference", required=True, choices=references)
    commands.add_parser("run", help="every reference, three calls per paragraph and model")
    args = parser.parse_args(argv)
    words = sys.argv[1:] if argv is None else argv
    provenance = {
        "commit": reader.commit(),
        "command": "uv run python bench/readability/checklist.py " + " ".join(words),
    }
    if args.command == "run":
        if not (RESULTS / PILOT).exists():
            print("error: run the pilot first", file=sys.stderr)
            return 1
        projected = json.loads((RESULTS / PILOT).read_text(encoding="utf-8"))["projected_usd"]
        if projected >= BUDGET:
            message = f"error: the pilot projects ${projected:.2f}, not under ${BUDGET:.2f}"
            print(message, file=sys.stderr)
            return 1
    found = [
        case
        for directory in build.discover()
        for case in cases(directory.name, build.build(build.load(directory)))
    ]
    piloting = args.command == "pilot"
    chosen = [case for case in found if not piloting or case.reference == args.reference]
    records = collect(chosen, 1 if piloting else CALLS, provenance["commit"], RAW)
    failed = [record for record in records if not quiz.usable(record)]
    if failed:
        print(f"error: {len(failed)} calls failed, first: {failed[0]['error']}", file=sys.stderr)
        print("run the command again to retry only those", file=sys.stderr)
        return 1
    if piloting:
        result = {
            **provenance,
            "reference": args.reference,
            **projection(records, len(asked(found))),
        }
        write(PILOT, json.dumps(result, indent=1) + "\n")
        print(json.dumps(result, indent=1))
        return 0
    result = {
        **provenance,
        "models": MODELS,
        "calls": CALLS,
        "cost_usd": sum(record["cost_usd"] for record in records),
        "checks": score(found, records),
    }
    write("checklist.json", json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    write("checklist.md", report(result))
    print(json.dumps({check: entry["held"] for check, entry in result["checks"].items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
