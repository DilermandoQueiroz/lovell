import argparse
import json
import random
import re
import sys
import tomllib
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import build
import checklist
import quiz
import reader

HERE = Path(__file__).parent
CORPUS = HERE / "paragraphs"
PAIRS = CORPUS / "pairs.toml"
RATINGS = CORPUS / "ratings.toml"
RESULTS = HERE / "results"
RAW = RESULTS / "raw" / "paragraphs"
PILOT = "paragraphs-pilot.json"
JUDGE = checklist.WEAK
MODELS = checklist.MODELS
CALLS = checklist.CALLS
BUDGET = 5.0
SEED = 0
DAMAGES = ("context", "conclusion", "shuffle", "merge")
QUESTIONS = ("promise", "conclusion", "connection")
CHOICES = ("A", "B", "either")
SINGLES = 6
RATED = 5
READABLE = 2
QUOTED = 4
LISTED = 10
PAIRS_WON = Fraction(3, 4)
DAMAGE_WON = Fraction(1, 2)
FALSE_ALARMS = Fraction(1, 10)
AGREEMENT = Fraction(3, 4)
DECIDED = 13
UNRESOLVED = re.compile(r"\brefs?\.")
PROMPT = (HERE / "paragraphs_prompt.md").read_text(encoding="utf-8")


@dataclass(frozen=True)
class Pair:
    id: int
    source: str
    damage: str
    original: str
    damaged: str


@dataclass(frozen=True)
class Rated:
    number: int
    pair: Pair
    a: str
    b: str

    def text(self, side: str) -> str:
        return getattr(self.pair, getattr(self, side.lower()))


def plain(text: str) -> str:
    return text.replace("\\%", "%").replace("\\&", "&")


def paragraphs(source: str) -> list[str]:
    text = (CORPUS / source / "original.tex").read_text(encoding="utf-8")
    return [
        plain(found)
        for found in checklist.eligible(text)
        if "$" not in found and not found.endswith(":") and not UNRESOLVED.search(found)
    ]


def sources() -> dict[str, list[str]]:
    return {directory.name: paragraphs(directory.name) for directory in build.discover(CORPUS)}


def singles(found: list[str]) -> list[int]:
    return sorted(random.Random(SEED).sample(range(len(found)), SINGLES))


def damaged(entry: dict, found: list[str]) -> str:
    parts = build.sentences(found[entry["paragraph"]])
    if entry["damage"] in ("context", "conclusion"):
        kept = [part for index, part in enumerate(parts) if index not in entry["cut"]]
    elif entry["damage"] == "shuffle":
        kept = [parts[index] for index in entry["order"]]
    else:
        kept = parts + build.sentences(found[entry["donor"]])[: entry["taken"]]
    return " ".join(kept)


def load(path: Path = PAIRS) -> list[dict]:
    return tomllib.loads(path.read_text(encoding="utf-8"))["pair"]


def pairs(corpus: dict[str, list[str]]) -> list[Pair]:
    return [
        Pair(
            entry["id"],
            entry["source"],
            entry["damage"],
            corpus[entry["source"]][entry["paragraph"]],
            damaged(entry, corpus[entry["source"]]),
        )
        for entry in load()
    ]


def draw(found: list[Pair]) -> list[Rated]:
    chance = random.Random(SEED)
    chosen = [
        pair
        for damage in DAMAGES
        for pair in chance.sample([pair for pair in found if pair.damage == damage], RATED)
    ]
    chance.shuffle(chosen)
    sides = [("original", "damaged"), ("damaged", "original")] * (len(chosen) // 2)
    chance.shuffle(sides)
    return [
        Rated(number, pair, *side)
        for number, (pair, side) in enumerate(zip(chosen, sides, strict=True), start=1)
    ]


def cases(corpus: dict[str, list[str]], found: list[Pair]) -> list[checklist.Case]:
    return [
        checklist.Case(pair.source, kind, pair.id, getattr(pair, kind))
        for pair in found
        for kind in ("original", "damaged")
    ] + [
        checklist.Case(source, "single", index, texts[index])
        for source, texts in corpus.items()
        for index in singles(texts)
    ]


def parsed(reply: str) -> dict:
    found = quiz.answers(reply)

    def written(name: str) -> str | None:
        value = found.get(name, 0)
        return "" if value is None else value.strip() if isinstance(value, str) else None

    delivered = str(found.get("delivered", "")).strip().lower()
    quotes = found.get("disconnected")
    listed = isinstance(quotes, list) and all(isinstance(quote, str) for quote in quotes)
    return {
        "promise": written("promise"),
        "delivered": delivered if delivered in ("yes", "no") else None,
        "conclusion": written("conclusion"),
        "disconnected": quotes if listed else None,
    }


def readable(answers: dict) -> bool:
    return None not in answers.values()


def quoted(quote: str, text: str) -> bool:
    wanted = quiz.normalize(quote)
    return len(wanted.split()) >= QUOTED and f" {wanted} " in f" {quiz.normalize(text)} "


def faults(answers: dict, text: str) -> dict[str, bool]:
    later = " ".join(build.sentences(text)[1:])
    return {
        "promise": not answers["promise"] or answers["delivered"] == "no",
        "conclusion": not quoted(answers["conclusion"], text),
        "connection": any(quoted(quote, later) for quote in answers["disconnected"]),
    }


def unmatched(answers: dict, text: str) -> int:
    quotes = [answers["conclusion"], *answers["disconnected"]]
    return sum(bool(quote) and not quoted(quote, text) for quote in quotes)


def judged(found: list[checklist.Case], records: list[dict], model: str) -> dict[str, dict | None]:
    raised: dict[str, list] = {case.id: [] for case in found}
    texts = {case.id: case.text for case in found}
    for record in records:
        if record["model"] == model and record["case"] in raised and readable(record["answers"]):
            raised[record["case"]].append(faults(record["answers"], texts[record["case"]]))
    return {
        case: {name: Fraction(sum(call[name] for call in calls), len(calls)) for name in QUESTIONS}
        if len(calls) >= READABLE
        else None
        for case, calls in raised.items()
    }


def flagged(shares: dict | None) -> bool:
    return shares is None or any(share > Fraction(1, 2) for share in shares.values())


def leaning(pair: Pair, shares: dict[str, dict | None]) -> str:
    original, worse = (
        shares[checklist.Case(pair.source, kind, pair.id, "").id]
        for kind in ("original", "damaged")
    )
    if original is None or worse is None:
        return "tie"
    difference = sum(worse.values()) - sum(original.values())
    return "original" if difference > 0 else "damaged" if difference < 0 else "tie"


def longer(pair: Pair) -> str:
    difference = len(pair.original.split()) - len(pair.damaged.split())
    return "original" if difference > 0 else "damaged" if difference < 0 else "tie"


def ratings(path: Path = RATINGS) -> dict[int, str]:
    if not path.exists():
        raise build.BuildError("the owner's answers are not recorded in ratings.toml yet")
    found = {
        entry["number"]: entry["choice"]
        for entry in tomllib.loads(path.read_text(encoding="utf-8"))["rating"]
    }
    if sorted(found) != list(range(1, len(DAMAGES) * RATED + 1)):
        raise build.BuildError("ratings.toml needs one answer for each of the rated pairs")
    if any(choice not in CHOICES for choice in found.values()):
        raise build.BuildError(f"a choice in ratings.toml is not one of {', '.join(CHOICES)}")
    return found


def preferred(drawn: list[Rated], choices: dict[int, str]) -> dict[int, str]:
    return {
        rated.pair.id: getattr(rated, choices[rated.number].lower())
        for rated in drawn
        if choices[rated.number] != "either"
    }


def agreement(owner: dict[int, str], leanings: dict[int, str]) -> dict:
    agreed = sum(leanings[pair] == side for pair, side in owner.items())
    enough = len(owner) >= DECIDED
    return {
        "agreed": agreed,
        "decided": len(owner),
        "ties": sum(leanings[pair] == "tie" for pair in owner),
        "enough": enough,
        "held": enough and agreed >= AGREEMENT * len(owner),
    }


def tally(found: list[Pair], leanings: dict[int, str]) -> dict:
    counts = {damage: Counter() for damage in DAMAGES}
    for pair in found:
        counts[pair.damage][leanings[pair.id]] += 1
    return {
        "won": sum(count["original"] for count in counts.values()),
        "pairs": len(found),
        "damages": {
            damage: {side: count[side] for side in ("original", "tie", "damaged")}
            for damage, count in counts.items()
        },
    }


def ordered(total: dict) -> bool:
    return total["won"] >= PAIRS_WON * total["pairs"] and all(
        count["original"] >= DAMAGE_WON * sum(count.values()) for count in total["damages"].values()
    )


def rate(chosen: list[checklist.Case], shares: dict[str, dict | None]) -> dict:
    known = [shares[case.id] for case in chosen if shares[case.id] is not None]
    return {
        "flagged": sum(flagged(shares[case.id]) for case in chosen),
        "texts": len(chosen),
        "undecided": len(chosen) - len(known),
        "questions": {
            name: sum(share[name] > Fraction(1, 2) for share in known) for name in QUESTIONS
        },
    }


def score(
    corpus: dict[str, list[str]], found: list[Pair], records: list[dict], choices: dict[int, str]
) -> dict:
    everything = cases(corpus, found)
    owner = preferred(draw(found), choices)
    damage = {pair.id: pair.damage for pair in found}
    alone = [case for case in everything if case.kind == "single"]
    readers = {}
    for model in MODELS:
        shares = judged(everything, records, model)
        leanings = {pair.id: leaning(pair, shares) for pair in found}
        total = tally(found, leanings)
        alarms = rate(alone, shares)
        bars = {
            "pairs": ordered(total),
            "false_alarms": alarms["flagged"] <= FALSE_ALARMS * alarms["texts"],
            "owner": agreement(owner, leanings)["held"],
        }
        readers[model] = {
            "pairs": total,
            "leanings": leanings,
            "singles": alarms,
            "originals": rate([case for case in everything if case.kind == "original"], shares),
            "damaged": {
                name: rate(
                    [
                        case
                        for case in everything
                        if case.kind == "damaged" and damage[case.index] == name
                    ],
                    shares,
                )
                for name in DAMAGES
            },
            "owner": agreement(owner, leanings),
            "bars": bars,
            "held": all(bars.values()),
        }
        if model == JUDGE:
            raised = [case for case in alone if flagged(shares[case.id])]
            listed = random.Random(SEED).sample(raised, min(LISTED, len(raised)))
    texts = {case.id: case.text for case in everything}
    lengths = {pair.id: longer(pair) for pair in found}
    return {
        "readers": readers,
        "held": readers[JUDGE]["held"],
        "owner": {
            "preferred": owner,
            "either": len(choices) - len(owner),
            "with_original": sum(side == "original" for side in owner.values()),
        },
        "longer": {"pairs": tally(found, lengths), "owner": agreement(owner, lengths)},
        "unreadable_replies": sum(not readable(record["answers"]) for record in records),
        "unmatched_quotes": sum(
            unmatched(record["answers"], texts[record["case"]])
            for record in records
            if readable(record["answers"])
        ),
        "to_label": [{"case": case.id, "text": case.text} for case in listed],
    }


def share(part: int, whole: int) -> str:
    return checklist.share(part, whole)


def verdict(held: bool) -> str:
    return "held" if held else "missed"


def report(result: dict) -> str:
    scores = result["score"]
    lines = [
        "# The paragraph questions",
        "",
        f"Commit `{result['commit']}`, command `{result['command']}`, "
        f"{result['calls']} calls per text and model, ${result['cost_usd']:.2f} spent.",
        "",
        f"Judged on `{JUDGE}`: **{'held' if scores['held'] else 'refuted'}**.",
        "",
        "| Reader | Pairs won | False alarms | Agreement with the owner |",
        "|---|---|---|---|",
    ]
    for model, entry in scores["readers"].items():
        bars, total, alone, owner = (entry[name] for name in ("bars", "pairs", "singles", "owner"))
        lines.append(
            f"| {model} | {share(total['won'], total['pairs'])}, {verdict(bars['pairs'])} "
            f"| {share(alone['flagged'], alone['texts'])}, {verdict(bars['false_alarms'])} "
            f"| {share(owner['agreed'], owner['decided'])}, {verdict(bars['owner'])} |"
        )
    length = scores["longer"]
    lines += [
        f"| the longer text | {share(length['pairs']['won'], length['pairs']['pairs'])} | – "
        f"| {share(length['owner']['agreed'], length['owner']['decided'])} |",
        "",
        f"The owner chose a side in {len(scores['owner']['preferred'])} pairs, the original in "
        f"{scores['owner']['with_original']} of them, and neither in {scores['owner']['either']}.",
        "",
        "## Per damage",
        "",
        "| Reader | Damage | Original favoured | Tie | Damaged favoured | Damaged text flagged |",
        "|---|---|---|---|---|---|",
    ]
    for model, entry in scores["readers"].items():
        for damage, count in entry["pairs"]["damages"].items():
            caught = entry["damaged"][damage]
            lines.append(
                f"| {model} | {damage} | {count['original']} | {count['tie']} "
                f"| {count['damaged']} | {share(caught['flagged'], caught['texts'])} |"
            )
    lines += [
        "",
        "## Per question",
        "",
        "Texts where most calls raised the question.",
        "",
        "| Reader | Question | Damaged | Originals | Singles |",
        "|---|---|---|---|---|",
    ]
    for model, entry in scores["readers"].items():
        for name in QUESTIONS:
            hits = sum(row["questions"][name] for row in entry["damaged"].values())
            size = sum(row["texts"] for row in entry["damaged"].values())
            lines.append(
                f"| {model} | {name} | {share(hits, size)} "
                f"| {share(entry['originals']['questions'][name], entry['originals']['texts'])} "
                f"| {share(entry['singles']['questions'][name], entry['singles']['texts'])} |"
            )
    lines += [
        "",
        f"Unreadable replies: {scores['unreadable_replies']}. "
        f"Quotes not found in the text: {scores['unmatched_quotes']}.",
        "",
        "## Flagged single paragraphs to label",
        "",
    ]
    for case in scores["to_label"]:
        lines.append(f"- `{case['case']}`: {' '.join(case['text'].split()[:15])} …")
    return "\n".join(lines) + "\n"


def sheet(drawn: list[Rated]) -> list[dict]:
    return [{"number": rated.number, "A": rated.text("A"), "B": rated.text("B")} for rated in drawn]


def key(drawn: list[Rated]) -> list[dict]:
    return [
        {
            "number": rated.number,
            "pair": rated.pair.id,
            "source": rated.pair.source,
            "damage": rated.pair.damage,
            "A": rated.a,
            "B": rated.b,
        }
        for rated in drawn
    ]


def dump(value) -> str:
    return json.dumps(value, indent=1, ensure_ascii=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="paragraphs", description="run the paragraph questions")
    commands = parser.add_subparsers(dest="command", required=True)
    corpus = sources()
    blind = commands.add_parser("sheet", help="write the pairs to rate and, apart, their key")
    blind.add_argument("--out", type=Path, required=True)
    pilot = commands.add_parser("pilot", help="one source, one call per text and model")
    pilot.add_argument("--source", required=True, choices=list(corpus))
    commands.add_parser("run", help="every text, three calls per model")
    args = parser.parse_args(argv)
    found = pairs(corpus)
    if args.command == "sheet":
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "sheet.json").write_text(dump(sheet(draw(found))), encoding="utf-8")
        (args.out / "key.json").write_text(dump(key(draw(found))), encoding="utf-8")
        return 0
    try:
        choices = ratings()
    except build.BuildError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    piloting = args.command == "pilot"
    if not piloting:
        if not (RESULTS / PILOT).exists():
            print("error: run the pilot first", file=sys.stderr)
            return 1
        projected = json.loads((RESULTS / PILOT).read_text(encoding="utf-8"))["projected_usd"]
        if projected >= BUDGET:
            message = f"error: the pilot projects ${projected:.2f}, not under ${BUDGET:.2f}"
            print(message, file=sys.stderr)
            return 1
    words = sys.argv[1:] if argv is None else argv
    provenance = {
        "commit": reader.commit(),
        "command": "uv run python bench/readability/paragraphs.py " + " ".join(words),
    }
    everything = cases(corpus, found)
    chosen = [case for case in everything if not piloting or case.reference == args.source]
    calls = 1 if piloting else CALLS
    records = checklist.collect(chosen, calls, provenance["commit"], RAW, PROMPT, parsed)
    failed = [record for record in records if not quiz.usable(record)]
    if failed:
        print(f"error: {len(failed)} calls failed, first: {failed[0]['error']}", file=sys.stderr)
        print("run the command again to retry only those", file=sys.stderr)
        return 1
    RESULTS.mkdir(exist_ok=True)
    if piloting:
        result = {
            **provenance,
            "source": args.source,
            **checklist.projection(records, len(everything)),
        }
        (RESULTS / PILOT).write_text(dump(result), encoding="utf-8")
        print(dump(result))
        return 0
    result = {
        **provenance,
        "models": MODELS,
        "calls": CALLS,
        "cost_usd": sum(record["cost_usd"] for record in records),
        "score": score(corpus, found, records, choices),
    }
    (RESULTS / "paragraphs.json").write_text(dump(result), encoding="utf-8")
    (RESULTS / "paragraphs.md").write_text(report(result), encoding="utf-8")
    print(json.dumps(result["score"]["readers"][JUDGE]["bars"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
