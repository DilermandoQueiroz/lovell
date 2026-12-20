import argparse
import json
import random
import re
import sys
import tomllib
from dataclasses import dataclass, replace
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).parent
CORPUS = HERE / "corpus"
BUILD = HERE / "build"
FILES = ("source.toml", "original.tex", "terms.toml", "key.toml", "disguise.toml")
MATH = re.compile(r"(?<!\\)\$[^$]*\$")
HEADING = re.compile(r"\\(?:sub)*section\*?\{")
NUMBER = re.compile(r"([-+]?)(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(\\?%)?")
BOUNDARY = re.compile(r"[.!?][)\]'\"]*\s+(?=[A-Z0-9\\$(\[`])")
ABBREVIATIONS = {"e.g.", "i.e.", "vs.", "cf.", "al.", "fig.", "figs.", "eq.", "eqs.", "sec."}
ABBREVIATIONS |= {"no.", "approx.", "resp.", "dr.", "mr.", "ms.", "prof.", "st."}
TABULAR = re.compile(
    r"(\\begin\{tabular\}\{)((?:[^{}]|\{[^{}]*\})*)(\})(.*?)(\\end\{tabular\})", re.DOTALL
)
COLUMN = re.compile(r"[lcrX]|[pmb]\{[^}]*\}")
ROW_END = re.compile(r"(\\\\(?:\[[^\]]*\])?)")
RULE = r"\\(?:hline|toprule|midrule|bottomrule|cline\{[^}]*\}|cmidrule(?:\([^)]*\))?\{[^}]*\})"
RULES = re.compile(rf"((?:\s*{RULE})*\s*)(.*)", re.DOTALL)
CELL = re.compile(r"(?<!\\)&")
CODENAMES = ("run A", "cfg-B")
DRIFTED = 4
BURIED = 5
SWAPPED = 10
SYNONYMS = {
    "often": "frequently",
    "however": "nevertheless",
    "many": "numerous",
    "describes": "explains",
    "simple": "straightforward",
    "shows": "demonstrates",
    "therefore": "thus",
    "large": "big",
    "example": "instance",
    "nearly": "almost",
    "suggests": "indicates",
    "also": "additionally",
    "important": "crucial",
    "roughly": "approximately",
    "usually": "typically",
    "quickly": "rapidly",
    "easily": "readily",
    "difficult": "hard",
    "entire": "whole",
    "choose": "select",
    "chosen": "selected",
    "clearly": "evidently",
    "particularly": "especially",
    "mostly": "largely",
    "completely": "entirely",
    "allows": "permits",
    "produces": "generates",
    "goal": "aim",
    "idea": "notion",
    "problem": "issue",
    "begin": "start",
    "build": "construct",
    "consider": "examine",
    "understand": "comprehend",
    "examples": "instances",
}


class BuildError(Exception):
    pass


@dataclass(frozen=True)
class Reference:
    id: str
    original: str
    terms: list[dict]
    key: list[dict]
    factor: float
    renames: dict[str, str]
    numbers: list[str]


@dataclass(frozen=True)
class Block:
    kind: str
    text: str


@dataclass(frozen=True)
class Context:
    terms: list[dict]
    seed: int
    guarded: set[str]


def load(directory: Path) -> Reference:
    missing = [name for name in FILES if not (directory / name).is_file()]
    if missing:
        raise BuildError(f"{directory.name}: missing {', '.join(missing)}")
    try:
        terms = tomllib.loads((directory / "terms.toml").read_text(encoding="utf-8"))
        key = tomllib.loads((directory / "key.toml").read_text(encoding="utf-8"))
        disguise = tomllib.loads((directory / "disguise.toml").read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise BuildError(f"{directory.name}: {error}") from error
    reference = Reference(
        id=directory.name,
        original=(directory / "original.tex").read_text(encoding="utf-8"),
        terms=terms.get("term", []),
        key=key.get("question", []),
        factor=disguise.get("factor", 1.0),
        renames=disguise.get("renames", {}),
        numbers=disguise.get("numbers", []),
    )
    validate(reference)
    return reference


def validate(reference: Reference) -> None:
    problems = []
    if not 1.05 <= reference.factor <= 1.3:
        problems.append(f"factor {reference.factor} is outside 1.05 to 1.3")
    for number in reference.numbers:
        if NUMBER.fullmatch(number) is None:
            problems.append(f"{number!r} in numbers is not a number")
        elif number_pattern([number]).search(reference.original) is None:
            problems.append(f"{number!r} in numbers does not occur in original.tex")
    for question in reference.key:
        if "number" in question and question["number"] not in reference.numbers:
            problems.append(f"key number {question['number']!r} is not listed in numbers")
    if len(reference.terms) < 4:
        problems.append(f"terms.toml has {len(reference.terms)} terms, needs 4")
    if problems:
        raise BuildError(f"{reference.id}: " + "; ".join(problems))


def number_pattern(numbers: list[str]) -> re.Pattern:
    options = "|".join(re.escape(number) for number in sorted(numbers, key=len, reverse=True))
    return re.compile(rf"(?<![\w.])(?<![A-Za-z]-)(?:{options})(?!\d)(?!\.\d)")


def scale(number: str, factor: float) -> str:
    match = NUMBER.fullmatch(number)
    if match is None:
        raise BuildError(f"{number!r} is not a number")
    sign, whole, decimals, percent = match.groups()
    places = Decimal(1).scaleb(-len(decimals or ""))
    value = Decimal(whole.replace(",", "") + "." + (decimals or "0"))
    ratio = Decimal(str(factor))
    if percent:
        hundred = Decimal(100)
        value = max(Decimal(0), hundred - (hundred - (-value if sign == "-" else value)) * ratio)
        sign = ""
    else:
        value *= ratio
    scaled = value.quantize(places, rounding=ROUND_HALF_UP)
    integer, _, fraction = f"{scaled:f}".partition(".")
    if "," in whole:
        integer = f"{int(integer):,}"
    return sign + integer + ("." + fraction if fraction else "") + (percent or "")


def disguiser(reference: Reference):
    renames = sorted(reference.renames, key=len, reverse=True)
    numbers = sorted(reference.numbers, key=len, reverse=True)
    options = [rf"(?<!\w){re.escape(name)}(?!\w)" for name in renames]
    if numbers:
        options.append(number_pattern(numbers).pattern)
    if not options:
        return lambda text: text
    pattern = re.compile("|".join(options))

    def substitute(match: re.Match) -> str:
        found = match.group(0)
        if found in reference.renames:
            return reference.renames[found]
        return scale(found, reference.factor)

    return lambda text: pattern.sub(substitute, text)


def transform(value, change):
    if isinstance(value, str):
        return change(value)
    if isinstance(value, list):
        return [transform(item, change) for item in value]
    if isinstance(value, dict):
        return {
            name: item if name in ("id", "kind") else transform(item, change)
            for name, item in value.items()
        }
    return value


def disguise(reference: Reference) -> tuple[list[Block], list[dict], list[dict]]:
    change = disguiser(reference)
    blocks = parse(change(reference.original))
    return blocks, transform(reference.terms, change), transform(reference.key, change)


def parse(text: str) -> list[Block]:
    blocks: list[Block] = []
    table: list[str] = []
    for chunk in re.split(r"\n\s*\n", text.strip()):
        if table or chunk.lstrip().startswith("\\begin{table"):
            table.append(chunk.strip())
            if "\\end{table" in chunk:
                blocks.append(Block("table", "\n\n".join(table)))
                table = []
            continue
        lines = chunk.strip().splitlines()
        if HEADING.match(lines[0]):
            blocks.append(Block("heading", lines[0].strip()))
            lines = lines[1:]
        if lines:
            blocks.append(Block("paragraph", " ".join(" ".join(lines).split())))
    if table:
        blocks.append(Block("table", "\n\n".join(table)))
    return blocks


def render(blocks: list[Block]) -> str:
    return "\n\n".join(block.text for block in blocks) + "\n"


def masked(text: str) -> str:
    return MATH.sub(lambda match: "$" + "x" * (len(match.group(0)) - 2) + "$", text)


def sentences(text: str) -> list[str]:
    cover = masked(text)
    parts, start = [], 0
    for match in BOUNDARY.finditer(cover):
        word = cover[start : match.start() + 1].split()[-1].lstrip("([{\"'`").lower()
        if word in ABBREVIATIONS:
            continue
        parts.append(text[start : match.start() + len(match.group(0).rstrip())])
        start = match.end()
    parts.append(text[start:])
    return [part for part in parts if part]


def paragraph(parts: list[str]) -> Block:
    return Block("paragraph", " ".join(parts))


def word(name: str) -> re.Pattern:
    return re.compile(rf"(?<![\w-]){re.escape(name)}(?![\w-])", re.IGNORECASE)


def outside_math(text: str, pattern: re.Pattern, change) -> str:
    pieces, start = [], 0
    for match in MATH.finditer(text):
        pieces.append(pattern.sub(change, text[start : match.start()]))
        pieces.append(match.group(0))
        start = match.end()
    pieces.append(pattern.sub(change, text[start:]))
    return "".join(pieces)


def count(text: str, pattern: re.Pattern) -> int:
    return len(pattern.findall(masked(text)))


def occurrences(blocks: list[Block], pattern: re.Pattern) -> list[tuple[int, int]]:
    found = []
    for index, block in enumerate(blocks):
        if block.kind != "paragraph":
            continue
        for position, sentence in enumerate(sentences(block.text)):
            found.extend([(index, position)] * count(sentence, pattern))
    return found


def remove(blocks: list[Block], doomed: set[tuple[int, int]]) -> list[Block]:
    kept = []
    for index, block in enumerate(blocks):
        if block.kind != "paragraph":
            kept.append(block)
            continue
        parts = [s for p, s in enumerate(sentences(block.text)) if (index, p) not in doomed]
        if parts:
            kept.append(paragraph(parts))
    return kept


def drift(blocks: list[Block], context: Context) -> tuple[list[Block], list[str]]:
    term = context.terms[0]
    name, avoid = term["name"], term.get("avoid", [])
    if len(avoid) < 2:
        raise BuildError(f"key term {name!r} needs 2 names in avoid, has {len(avoid)}")
    pattern = word(name)
    total = sum(count(block.text, pattern) for block in blocks)
    if total < DRIFTED:
        raise BuildError(f"key term {name!r} occurs {total} times, needs {DRIFTED}")
    cycle = (avoid[0], name, avoid[1])
    seen = 0

    def change(match: re.Match) -> str:
        nonlocal seen
        seen += 1
        chosen = cycle[(seen - 2) % len(cycle)]
        return match.group(0) if seen == 1 or chosen == name else chosen

    drifted = [replace(block, text=outside_math(block.text, pattern, change)) for block in blocks]
    return drifted, [avoid[0], avoid[1]]


def late(blocks: list[Block], context: Context) -> tuple[list[Block], list[str]]:
    name = context.terms[0]["name"]
    found = occurrences(blocks, word(name))
    if len(found) < 3:
        raise BuildError(f"key term {name!r} occurs {len(found)} times in paragraphs, needs 3")
    first = found[0]
    target = next((spot for spot in found[2:] if spot != first), None)
    if target is None:
        raise BuildError(f"key term {name!r} has no third occurrence outside its first sentence")
    moved = sentences(blocks[first[0]].text)[first[1]]
    result = []
    for index, block in enumerate(blocks):
        if block.kind != "paragraph":
            result.append(block)
            continue
        parts = []
        for position, sentence in enumerate(sentences(block.text)):
            if (index, position) != first:
                parts.append(sentence)
            if (index, position) == target:
                parts.append(moved)
        if parts:
            result.append(paragraph(parts))
    return result, [name]


def internal(blocks: list[Block], context: Context) -> tuple[list[Block], list[str]]:
    chosen = [term["name"] for term in context.terms[1:3]]
    doomed = set()
    for name in chosen:
        found = occurrences(blocks, word(name))
        if len(found) < 2:
            raise BuildError(f"term {name!r} occurs {len(found)} times in paragraphs, needs 2")
        doomed.add(found[0])
    kept = remove(blocks, doomed)
    codes = dict(zip((name.lower() for name in chosen), CODENAMES, strict=True))
    names = sorted(chosen, key=len, reverse=True)
    pattern = re.compile(
        "|".join(rf"(?<![\w-]){re.escape(name)}(?![\w-])" for name in names), re.IGNORECASE
    )
    renamed = [
        replace(block, text=outside_math(block.text, pattern, lambda m: codes[m[0].lower()]))
        for block in kept
    ]
    text = render(renamed)
    for name, code in zip(chosen, CODENAMES, strict=True):
        if code not in text:
            raise BuildError(f"term {name!r} occurs only in the sentence D3 deletes")
    return renamed, list(CODENAMES)


def buried(blocks: list[Block], context: Context) -> tuple[list[Block], list[str]]:
    eligible = [
        index
        for index, block in enumerate(blocks)
        if block.kind == "paragraph" and len(sentences(block.text)) >= 3
    ]
    if len(eligible) < BURIED:
        raise BuildError(f"{len(eligible)} paragraphs have at least 3 sentences, needs {BURIED}")
    chosen = sorted(random.Random(context.seed).sample(eligible, BURIED))
    result, moved = list(blocks), []
    for index in chosen:
        first, *rest = sentences(blocks[index].text)
        result[index] = paragraph([*rest, first])
        moved.append(first)
    return result, moved


@dataclass(frozen=True)
class Row:
    prefix: str
    cells: list[str]
    end: str


def rows(body: str) -> list[Row]:
    pieces = ROW_END.split(body)
    result = []
    for index in range(0, len(pieces), 2):
        match = RULES.fullmatch(pieces[index])
        end = pieces[index + 1] if index + 1 < len(pieces) else ""
        content = match.group(2)
        cells = [cell.strip() for cell in CELL.split(content)] if content.strip() else []
        result.append(Row(match.group(1), cells, end))
    return result


def unrows(table: list[Row]) -> str:
    parts = []
    for row in table:
        cells = " & ".join(row.cells)
        parts.append(row.prefix + cells + (" " if cells and row.end else "") + row.end)
    return "".join(parts)


def tabular(block: Block) -> tuple[re.Match | None, list[Row]]:
    match = TABULAR.search(block.text)
    if match is None:
        return None, []
    return match, rows(match.group(4))


def with_rows(block: Block, match: re.Match, spec: str, table: list[Row]) -> Block:
    text = block.text
    head, tail = text[: match.start()], text[match.end() :]
    rebuilt = match.group(1) + spec + match.group(3) + unrows(table) + match.group(5)
    return Block("table", head + rebuilt + tail)


def data(table: list[Row]) -> list[int]:
    return [index for index, row in enumerate(table) if row.cells]


def dump(blocks: list[Block], context: Context) -> tuple[list[Block], list[str]]:
    for index, block in enumerate(blocks):
        if block.kind != "table":
            continue
        match, table = tabular(block)
        filled = data(table)
        if not filled or len(table[filled[0]].cells) < 3:
            continue
        header = table[filled[0]].cells
        clauses = [
            f"{table[row].cells[0]}, {header[column]} is {table[row].cells[column]}"
            for row in filled[1:]
            for column in range(2, min(len(header), len(table[row].cells)))
        ]
        if not clauses:
            raise BuildError("the first table with 3 columns has no body rows")
        cut = [replace(row, cells=row.cells[:2]) for row in table]
        spec = "".join(COLUMN.findall(match.group(2))[:2])
        text = "For " + "; for ".join(clauses) + "."
        result = [*blocks[:index], with_rows(block, match, spec, cut), Block("paragraph", text)]
        return result + blocks[index + 1 :], [text]
    raise BuildError("no table has at least 3 columns")


def split(blocks: list[Block], context: Context) -> tuple[list[Block], list[str]]:
    candidates = [i for i, block in enumerate(blocks) if block.kind == "paragraph"]
    if not candidates:
        raise BuildError("no paragraph to split")
    index = max(candidates, key=lambda i: (len(blocks[i].text), -i))
    parts = sentences(blocks[index].text)
    if len(parts) < 2:
        raise BuildError("the longest paragraph has a single sentence")
    middle = len(parts) // 2
    halves = [paragraph(parts[:middle]), paragraph(parts[middle:])]
    return [*blocks[:index], *halves, *blocks[index + 1 :]], []


def protected(terms: list[dict], renames: dict[str, str], key: list[dict]) -> set[str]:
    names = [term["name"] for term in terms]
    names += [alias for term in terms for alias in term.get("avoid", [])]
    names += [*renames, *renames.values()]
    names += [answer for question in key for answer in question.get("answer", [])]
    return {piece.lower() for name in names for piece in re.findall(r"\w+", name)}


def synonyms(blocks: list[Block], context: Context) -> tuple[list[Block], list[str]]:
    prose = " ".join(masked(block.text) for block in blocks if block.kind == "paragraph")
    present = [
        common
        for common in SYNONYMS
        if common not in context.guarded
        and re.search(rf"(?<![\\\w-]){common}(?![\w-])", prose, re.I)
    ]
    if len(present) < SWAPPED:
        raise BuildError(f"{len(present)} words of the synonym table occur, needs {SWAPPED}")
    chosen = present[:SWAPPED]
    pattern = re.compile(rf"(?<![\\\w-])({'|'.join(chosen)})(?![\w-])", re.IGNORECASE)

    def change(match: re.Match) -> str:
        found, swap = match.group(0), SYNONYMS[match.group(0).lower()]
        return swap[0].upper() + swap[1:] if found[0].isupper() else swap

    return [
        replace(block, text=outside_math(block.text, pattern, change))
        if block.kind == "paragraph"
        else block
        for block in blocks
    ], []


def reorder(blocks: list[Block], context: Context) -> tuple[list[Block], list[str]]:
    for index, block in enumerate(blocks):
        if block.kind != "table":
            continue
        match, table = tabular(block)
        filled = data(table)
        if len(filled) < 3:
            raise BuildError("the first table has fewer than 2 body rows")
        body = filled[1:]
        flipped = list(table)
        for spot, source in zip(body, reversed(body), strict=True):
            flipped[spot] = replace(table[spot], cells=table[source].cells)
        return [
            *blocks[:index],
            with_rows(block, match, match.group(2), flipped),
            *blocks[index + 1 :],
        ], []
    raise BuildError("no table")


VARIANTS = {
    "D1": ("degradation", drift),
    "D2": ("degradation", late),
    "D3": ("degradation", internal),
    "D4": ("degradation", buried),
    "D5": ("degradation", dump),
    "K1": ("decoy", split),
    "K2": ("decoy", synonyms),
    "K3": ("decoy", reorder),
}


def tables(value) -> bool:
    return isinstance(value, list) and bool(value) and all(isinstance(i, dict) for i in value)


def dumps(data: dict) -> str:
    scalars = [f"{name} = {literal(value)}" for name, value in data.items() if not tables(value)]
    sections = [
        "\n".join([f"[[{name}]]", *(f"{field} = {literal(item)}" for field, item in entry.items())])
        for name, value in data.items()
        if tables(value)
        for entry in value
    ]
    return "\n\n".join(part for part in ["\n".join(scalars), *sections] if part) + "\n"


def literal(value) -> str:
    if isinstance(value, list):
        return "[" + ", ".join(literal(item) for item in value) + "]"
    if isinstance(value, dict):
        return "{ " + ", ".join(f"{json.dumps(k)} = {literal(v)}" for k, v in value.items()) + " }"
    return json.dumps(value, ensure_ascii=False)


def build(reference: Reference, seed: int = 0) -> dict[str, str]:
    blocks, terms, key = disguise(reference)
    files = {
        "reference.tex": render(blocks),
        "terms.toml": dumps({"term": terms}),
        "key.toml": dumps({"question": key}),
    }
    guarded = protected(terms, reference.renames, key) | protected(reference.terms, {}, [])
    context = Context(terms, seed, guarded)
    manifest = []
    for name, (kind, step) in VARIANTS.items():
        try:
            changed, quotes = step(blocks, context)
        except BuildError as error:
            raise BuildError(f"{reference.id}: {name}: {error}") from error
        files[f"{name}.tex"] = render(changed)
        manifest.append({"id": name, "kind": kind, "quotes": quotes})
    files["manifest.toml"] = dumps({"seed": seed, "variant": manifest})
    return files


def discover(root: Path = CORPUS) -> list[Path]:
    return sorted(path for path in root.iterdir() if path.is_dir()) if root.is_dir() else []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the disguised and degraded references.")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    parser.add_argument("--out", type=Path, default=BUILD)
    args = parser.parse_args(argv)
    try:
        for directory in discover(args.corpus):
            files = build(load(directory), args.seed)
            target = args.out / directory.name
            target.mkdir(parents=True, exist_ok=True)
            for name, content in files.items():
                (target / name).write_text(content, encoding="utf-8")
            print(f"{directory.name}: {len(files)} files")
    except BuildError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
