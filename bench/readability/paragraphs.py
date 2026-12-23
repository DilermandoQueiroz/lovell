import argparse
import hashlib
import json
import random
import re
import sys
import tomllib
import urllib.request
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
PARAREVAL = CORPUS / "parareval.toml"
CACHE = HERE / "cache" / "parareval"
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
CHOICES = ("A", "B", "either", "none")
SIDES = ("A", "B")
SINGLES = 6
RATED = 5
READABLE = 2
QUOTED = 4
LISTED = 10
PAIRS_WON = Fraction(3, 4)
DAMAGE_WON = Fraction(1, 2)
FALSE_ALARMS = Fraction(1, 10)
PILOTED = 5
BATCH = 16
ASKED = "Rewriting_medium"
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
class Revisions:
    id: int
    a: str
    b: str
    chosen: str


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


def favoured(shares: dict[str, dict | None], sides: dict[str, str]) -> str:
    (first, one), (second, other) = ((side, shares[case]) for side, case in sides.items())
    if one is None or other is None:
        return "tie"
    difference = sum(other.values()) - sum(one.values())
    return first if difference > 0 else second if difference < 0 else "tie"


def leaning(pair: Pair, shares: dict[str, dict | None]) -> str:
    kinds = ("original", "damaged")
    return favoured(
        shares, {kind: checklist.Case(pair.source, kind, pair.id, "").id for kind in kinds}
    )


def longer(texts: dict[str, str]) -> str:
    (first, one), (second, other) = ((side, len(text.split())) for side, text in texts.items())
    return first if one > other else second if one < other else "tie"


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
        if choices[rated.number] in SIDES
    }


def agreement(chosen: dict[int, str], leanings: dict[int, str]) -> dict:
    ties = sum(leanings[pair] == "tie" for pair in chosen)
    return {
        "agreed": sum(leanings[pair] == side for pair, side in chosen.items()),
        "decided": len(chosen) - ties,
        "ties": ties,
        "pairs": len(chosen),
    }


def usable(row: dict) -> bool:
    texts = [row[f"model_{side}_paragraph"].strip() for side in SIDES]
    answers = row["eval_annotation"]
    return (
        answers.get(ASKED) in SIDES
        and "No" not in (answers["relatedness_A"], answers["relatedness_B"])
        and all(len(build.sentences(text)) >= checklist.SHORTEST for text in texts)
        and not any("$" in text or "\n" in text or text.endswith(":") for text in texts)
    )


def selected(rows: list[dict]) -> list[int]:
    groups: dict[str, list[int]] = {}
    for row in filter(usable, rows):
        groups.setdefault(row["id_paragraph"], []).append(row["id_pairing"])
    chance = random.Random(SEED)
    drawn = [chance.choice(sorted(groups[name])) for name in sorted(groups)]
    chance.shuffle(drawn)
    return drawn


def dataset(name: str = "main") -> list[dict]:
    entry = tomllib.loads(PARAREVAL.read_text(encoding="utf-8"))["file"][name]
    path = CACHE / entry["name"]
    if not path.exists():
        raise build.BuildError("ParaReval is not here yet: run paragraphs.py fetch")
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != entry["sha256"]:
        raise build.BuildError(f"{path.name} does not match the checksum in {PARAREVAL.name}")
    return [json.loads(line) for line in content.decode("utf-8").splitlines()]


def fetch() -> None:
    source = tomllib.loads(PARAREVAL.read_text(encoding="utf-8"))
    CACHE.mkdir(parents=True, exist_ok=True)
    for entry in source["file"].values():
        url = f"{source['raw']}/{source['commit']}/{entry['name']}"
        with urllib.request.urlopen(url, timeout=60) as reply:
            (CACHE / entry["name"]).write_bytes(reply.read())


def matched(first: list[dict], second: dict[int, dict]) -> dict:
    answers = [
        (row["eval_annotation"][ASKED], second[row["id_pairing"]]["eval_annotation"].get(ASKED))
        for row in first
        if row["id_pairing"] in second
    ]
    both = [pair for pair in answers if pair[1] in SIDES]
    return {"decided_by_both": len(both), "agreed": sum(one == other for one, other in both)}


def described(rows: list[dict], again: list[dict]) -> dict:
    second = {row["id_pairing"]: row for row in again}
    decided = [row for row in rows if row["eval_annotation"].get(ASKED) in SIDES]
    followed = [
        (row["eval_annotation"][ASKED], [side for side in SIDES if related(row, side)])
        for row in decided
    ]
    alone = [(chosen, sides[0]) for chosen, sides in followed if len(sides) == 1]
    kept = [row for row in decided if usable(row)]
    return {
        "decided": len(decided),
        "one_followed_the_instruction": len(alone),
        "and_was_chosen": sum(chosen == side for chosen, side in alone),
        "usable": len(kept),
        "usable_paragraphs": len({row["id_paragraph"] for row in kept}),
        "two_annotators": matched(decided, second),
        "two_annotators_usable": matched(kept, second),
    }


def related(row: dict, side: str) -> bool:
    return row["eval_annotation"][f"relatedness_{side}"] != "No"


def revisions(rows: list[dict]) -> list[Revisions]:
    ids = tomllib.loads(PARAREVAL.read_text(encoding="utf-8"))["pairs"]
    if selected(rows) != ids:
        raise build.BuildError(f"the pairs in {PARAREVAL.name} are not the ones the seed draws")
    known = {row["id_pairing"]: row for row in rows}
    return [
        Revisions(
            number,
            known[number]["model_A_paragraph"].strip(),
            known[number]["model_B_paragraph"].strip(),
            known[number]["eval_annotation"][ASKED],
        )
        for number in ids
    ]


def versions(people: list[Revisions]) -> list[checklist.Case]:
    return [
        checklist.Case("parareval", side, pair.id, getattr(pair, side.lower()))
        for pair in people
        for side in SIDES
    ]


def readers(people: list[Revisions], records: list[dict]) -> dict:
    shares = judged(versions(people), records, JUDGE)
    leanings = {
        pair.id: favoured(
            shares, {side: checklist.Case("parareval", side, pair.id, "").id for side in SIDES}
        )
        for pair in people
    }
    lengths = {pair.id: longer({"A": pair.a, "B": pair.b}) for pair in people}
    choices = {pair.id: pair.chosen for pair in people}
    return {
        **agreement(choices, leanings),
        "leanings": leanings,
        "longer": agreement(choices, lengths),
    }


def textless(record: dict, text: str) -> dict:
    kept = {name: value for name, value in record.items() if name not in ("reply", "answers")}
    known = readable(record["answers"])
    return kept | {"faults": faults(record["answers"], text) if known else None}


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
    corpus: dict[str, list[str]],
    found: list[Pair],
    records: list[dict],
    choices: dict[int, str],
    people: list[Revisions],
) -> dict:
    everything = cases(corpus, found)
    owner = preferred(draw(found), choices)
    damage = {pair.id: pair.damage for pair in found}
    alone = [case for case in everything if case.kind == "single"]
    scored = {}
    for model in MODELS:
        shares = judged(everything, records, model)
        leanings = {pair.id: leaning(pair, shares) for pair in found}
        total = tally(found, leanings)
        alarms = rate(alone, shares)
        bars = {
            "pairs": ordered(total),
            "false_alarms": alarms["flagged"] <= FALSE_ALARMS * alarms["texts"],
        }
        scored[model] = {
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
    texts = {case.id: case.text for case in [*everything, *versions(people)]}
    lengths = {
        pair.id: longer({"original": pair.original, "damaged": pair.damaged}) for pair in found
    }
    return {
        "readers": scored,
        "held": scored[JUDGE]["held"],
        "parareval": readers(people, records),
        "owner": {
            "preferred": owner,
            "either": sum(choice == "either" for choice in choices.values()),
            "unanswered": sum(choice == "none" for choice in choices.values()),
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


def outcome(held: bool) -> str:
    return "not refuted, not confirmed by people" if held else "refuted"


def report(result: dict) -> str:
    scores = result["score"]
    lines = [
        "# The paragraph questions",
        "",
        f"Commit `{result['commit']}`, command `{result['command']}`, "
        f"{result['calls']} calls per text and model, ${result['cost_usd']:.2f} spent.",
        "",
        f"Judged on `{JUDGE}`: **{outcome(scores['held'])}**. "
        "ParaReval and the owner's answers are reported, not judged.",
        "",
        "| Reader | Pairs won | False alarms | Agreement with ParaReval | Its ties |",
        "|---|---|---|---|---|",
    ]
    for model, entry in scores["readers"].items():
        bars, total, alone = (entry[name] for name in ("bars", "pairs", "singles"))
        people = scores["parareval"]
        said = [share(people["agreed"], people["decided"]), share(people["ties"], people["pairs"])]
        lines.append(
            f"| {model} | {share(total['won'], total['pairs'])}, {verdict(bars['pairs'])} "
            f"| {share(alone['flagged'], alone['texts'])}, {verdict(bars['false_alarms'])} "
            f"| {' | '.join(said if model == JUDGE else ['–', '–'])} |"
        )
    length = scores["longer"]
    reach = scores["parareval"]["longer"]
    owner = scores["owner"]
    lines += [
        f"| the longer text | {share(length['pairs']['won'], length['pairs']['pairs'])} | – "
        f"| {share(reach['agreed'], reach['decided'])} | {share(reach['ties'], reach['pairs'])} |",
        "",
        f"The owner chose a side in {len(owner['preferred'])} pairs, the original in "
        f"{owner['with_original']} of them, answered “either” in {owner['either']} and left "
        f"{owner['unanswered']} unanswered.",
        "",
        "| Reader | Favours the text the owner chose | Ties |",
        "|---|---|---|",
        *(
            f"| {model} | {share(entry['owner']['agreed'], entry['owner']['pairs'])} "
            f"| {entry['owner']['ties']} |"
            for model, entry in scores["readers"].items()
        ),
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


def projection(records: list[dict], corpus_texts: int, people: list[Revisions]) -> dict:
    spent: dict[str, dict[str, dict]] = {}
    for part, models in (("articles", MODELS), ("parareval", (JUDGE,))):
        for model in models:
            costs = [
                record["cost_usd"]
                for record in records
                if record["model"] == model
                and record["case"].startswith("parareval/") == (part == "parareval")
            ]
            texts = corpus_texts if part == "articles" else 2 * len(people)
            mean = sum(costs) / len(costs)
            spent.setdefault(part, {})[model] = {
                "mean_call_usd": mean,
                "full_calls": texts * CALLS,
                "projected_usd": mean * texts * CALLS,
            }
    rows = [row for part in spent.values() for row in part.values()]
    return {
        "pilot_usd": sum(record["cost_usd"] for record in records),
        "pilot_calls": len(records),
        "unreadable_replies": sum(not readable(record["answers"]) for record in records),
        "parts": spent,
        "full_calls": sum(row["full_calls"] for row in rows),
        "projected_usd": sum(row["projected_usd"] for row in rows),
    }


def spent() -> float:
    return sum(
        record["cost_usd"]
        for raw in (RAW, CACHE / "replies")
        for record in checklist.stored(raw).values()
    )


def gather(
    everything: list[checklist.Case], people: list[Revisions], commit: str, means: dict[str, float]
) -> list[dict]:
    outside = versions(people)
    names = list(dict.fromkeys(case.reference for case in everything))
    groups = [[case for case in everything if case.reference == name] for name in names]
    steps = [(JUDGE, group, CALLS, RAW) for group in groups]
    steps += [
        (JUDGE, outside[start : start + BATCH], CALLS, CACHE / "replies")
        for start in range(0, len(outside), BATCH)
    ]
    steps += [
        (model, group, calls, RAW)
        for model in MODELS
        if model != JUDGE
        for calls in range(1, CALLS + 1)
        for group in groups
    ]
    records = {}
    for model, group, calls, raw in steps:
        known = checklist.stored(raw)
        had = sum(key[1] == model and key[0] in {case.id for case in group} for key in known)
        due = (len(group) * calls - had) * means[model]
        if due > 0 and spent() + due >= BUDGET:
            raise build.BuildError(
                f"stopped at ${spent():.2f} before {model} on {group[0].reference}, call {calls}"
            )
        for record in checklist.collect(group, calls, commit, raw, PROMPT, parsed, (model,)):
            if not quiz.usable(record):
                raise build.BuildError(
                    f"a call failed: {record['error']}; run again to retry only what is missing"
                )
            records[checklist.key(record)] = record
        print(f"{model} {group[0].reference} x{calls}: ${spent():.2f}", file=sys.stderr)
    return list(records.values())


def dump(value) -> str:
    return json.dumps(value, indent=1, ensure_ascii=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="paragraphs", description="run the paragraph questions")
    commands = parser.add_subparsers(dest="command", required=True)
    corpus = sources()
    blind = commands.add_parser("sheet", help="write the pairs to rate and, apart, their key")
    blind.add_argument("--out", type=Path, required=True)
    commands.add_parser("fetch", help="download ParaReval to the cache and describe it")
    trial = commands.add_parser(
        "pilot", help="one source and the first ParaReval pairs, one call per text and model"
    )
    trial.add_argument("--source", required=True, choices=list(corpus))
    commands.add_parser("run", help="every text, three calls per model")
    args = parser.parse_args(argv)
    found = pairs(corpus)
    if args.command == "sheet":
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "sheet.json").write_text(dump(sheet(draw(found))), encoding="utf-8")
        (args.out / "key.json").write_text(dump(key(draw(found))), encoding="utf-8")
        return 0
    try:
        if args.command == "fetch":
            fetch()
            print(dump(described(dataset(), dataset("second"))))
            return 0
        choices = ratings()
        people = revisions(dataset())
    except build.BuildError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    if args.command == "run":
        if not (RESULTS / PILOT).exists():
            print("error: run the pilot first", file=sys.stderr)
            return 1
        pilot = json.loads((RESULTS / PILOT).read_text(encoding="utf-8"))
        if pilot["projected_usd"] >= BUDGET:
            projected = pilot["projected_usd"]
            message = f"error: the pilot projects ${projected:.2f}, not under ${BUDGET:.2f}"
            print(message, file=sys.stderr)
            return 1
    words = sys.argv[1:] if argv is None else argv
    provenance = {
        "commit": reader.commit(),
        "command": "uv run python bench/readability/paragraphs.py " + " ".join(words),
    }
    everything = cases(corpus, found)
    RESULTS.mkdir(exist_ok=True)
    if args.command == "pilot":
        chosen = [case for case in everything if case.reference == args.source]
        compared = versions(people[:PILOTED])
        records = checklist.collect(chosen, 1, provenance["commit"], RAW, PROMPT, parsed)
        records += checklist.collect(
            compared, 1, provenance["commit"], CACHE / "replies", PROMPT, parsed, (JUDGE,)
        )
        failed = [record for record in records if not quiz.usable(record)]
        if failed:
            print(
                f"error: {len(failed)} calls failed, first: {failed[0]['error']}", file=sys.stderr
            )
            print("run the command again to retry only those", file=sys.stderr)
            return 1
        result = {
            **provenance,
            "source": args.source,
            **projection(records, len(everything), people),
        }
        (RESULTS / PILOT).write_text(dump(result), encoding="utf-8")
        print(dump(result))
        return 0
    means = {model: row["mean_call_usd"] for model, row in pilot["parts"]["articles"].items()}
    try:
        records = gather(everything, people, provenance["commit"], means)
    except build.BuildError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    result = {
        **provenance,
        "models": MODELS,
        "calls": CALLS,
        "cost_usd": spent(),
        "score": score(corpus, found, records, choices, people),
    }
    texts = {case.id: case.text for case in versions(people)}
    (RESULTS / "paragraphs-parareval.jsonl").write_text(
        "".join(
            json.dumps(textless(record, texts[record["case"]])) + "\n"
            for record in records
            if record["case"] in texts
        ),
        encoding="utf-8",
    )
    (RESULTS / "paragraphs.json").write_text(dump(result), encoding="utf-8")
    (RESULTS / "paragraphs.md").write_text(report(result), encoding="utf-8")
    print(json.dumps(result["score"]["readers"][JUDGE]["bars"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
