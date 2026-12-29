import argparse
import json
import math
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

import reviews

NEAR = 3
DRAWS = 10_000
RANGE = re.compile(r"^(?P<path>.+?):(?P<low>\d+)(?:-(?P<high>\d+))?$")


def place(finding: dict) -> tuple[str | None, int | None, int | None]:
    path, line = finding["path"], finding["line"]
    if path is None:
        return None, None, None
    low = high = line
    if line is None and (match := RANGE.match(path)):
        path, low = match["path"], int(match["low"])
        high = int(match["high"] or low)
    return path.removeprefix("./"), low, high


def is_near(finding: dict, path: str, ranges: list) -> bool:
    where, low, high = place(finding)
    if where != path or low is None:
        return False
    return any(low <= end + NEAR and high >= start - NEAR for start, end in ranges)


def catches(finding: dict, case: dict) -> bool:
    line = reviews.site_line(case)
    where = place(finding)[0] or ""
    said = f"{where} {finding['text']}"
    named = is_near(finding, case["site"]["path"], [[line, line]]) or re.search(case["name"], said)
    return bool(named and re.search(case["defect"], finding["text"], re.IGNORECASE))


def mark(row: dict, case: dict) -> dict:
    caught = [finding for finding in row["findings"] if "site" in case and catches(finding, case)]
    return {
        "group": case["id"],
        "arm": row["arm"],
        "planted": "site" in case,
        "place": case.get("place"),
        "caught": bool(caught),
        "extra": len(row["findings"]) - len(caught),
    }


def mean(values: list) -> float | None:
    return sum(values) / len(values) if values else None


def by_group(rows: list[dict], arm: str, value: str) -> dict[str, float]:
    groups = defaultdict(list)
    for row in rows:
        if row["arm"] == arm:
            groups[row["group"]].append(float(row[value]))
    return {group: mean(values) for group, values in groups.items()}


def interval(values: list[float], seed: int = reviews.SEED) -> list[float] | None:
    if not values:
        return None
    rng = random.Random(seed)
    draws = sorted(mean(rng.choices(values, k=len(values))) for _ in range(DRAWS))
    return [draws[int(0.025 * DRAWS)], draws[int(0.975 * DRAWS) - 1]]


def rate(rows: list[dict], arm: str, value: str) -> dict:
    groups = list(by_group(rows, arm, value).values())
    return {"mean": mean(groups), "interval": interval(groups), "groups": len(groups)}


def gain(rows: list[dict], arm: str, value: str, base: str = "today") -> dict:
    ours, theirs = by_group(rows, arm, value), by_group(rows, base, value)
    pairs = [ours[group] - theirs[group] for group in sorted(ours.keys() & theirs.keys())]
    return {"mean": mean(pairs), "interval": interval(pairs), "groups": len(pairs)}


def pairs_needed(differ: float, effect: float) -> int:
    if not 0 < effect <= differ:
        raise ValueError("the effect must be above 0 and at most the share of pairs that differ")
    spread = 1.96 * math.sqrt(differ) + 0.8416 * math.sqrt(differ - effect**2)
    return math.ceil((spread / effect) ** 2)


def percent(result: dict, signed: bool = False) -> str:
    if result["mean"] is None:
        return "n/a"
    form = "{:+.0f}" if signed else "{:.0f}"
    low, high = (form.format(100 * value) for value in result["interval"])
    return f"{form.format(100 * result['mean'])}% [{low}, {high}]"


def count(result: dict, signed: bool = False) -> str:
    if result["mean"] is None:
        return "n/a"
    form = "{:+.2f}" if signed else "{:.2f}"
    low, high = (form.format(value) for value in result["interval"])
    return f"{form.format(result['mean'])} [{low}, {high}]"


def amount(value: float | None, form: str = ",.0f") -> str:
    return "n/a" if value is None else format(value, form)


def cost(rows: list[dict], arm: str) -> dict:
    mine = [row for row in rows if row["arm"] == arm]
    tokens = [row["tokens"] for row in mine if row["tokens"]]
    return {
        "reviews": len(mine),
        "unreadable": sum(1 for row in mine if row["error"]),
        "opened none": sum(1 for row in mine if not row["opened"]),
        "opened": mean([len(row["opened"]) for row in mine]),
        "commands": mean([row["commands"] for row in mine]),
        "fresh": mean([item["input_tokens"] - item["cached_input_tokens"] for item in tokens]),
        "cached": mean([item["cached_input_tokens"] for item in tokens]),
        "output": mean([item["output_tokens"] for item in tokens]),
        "seconds": mean([row["seconds"] for row in mine if row["seconds"] is not None]),
    }


def cost_table(rows: list[dict]) -> list[str]:
    lines = [
        "| Arm | Reviews | Unreadable | Opened no file | Files opened | Commands "
        "| Fresh input | Cached input | Output | Seconds |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for arm in reviews.ARMS:
        item = cost(rows, arm)
        if item["reviews"]:
            lines.append(
                f"| {arm} | {item['reviews']} | {item['unreadable']} | {item['opened none']} "
                f"| {item['opened']:.1f} | {item['commands']:.1f} | {amount(item['fresh'])} "
                f"| {amount(item['cached'])} | {amount(item['output'])} "
                f"| {amount(item['seconds'])} |"
            )
    return lines


def planted_report(rows: list[dict], cases: dict[str, dict]) -> str:
    marks = [mark(row, cases[row["case"]]) for row in rows]
    planted = [row for row in marks if row["planted"]]
    clean = [row for row in marks if not row["planted"]]
    near = [row for row in planted if row["place"] == "same file"]
    far = [row for row in planted if row["place"] == "other file"]
    lines = [
        "| Arm | Caught | Same file | Other file | Change from today "
        "| Extra findings, planted | Findings per clean change |",
        "|---|---|---|---|---|---|---|",
    ]
    for arm in reviews.ARMS:
        moved = "" if arm == "today" else percent(gain(planted, arm, "caught"), signed=True)
        lines.append(
            f"| {arm} | {percent(rate(planted, arm, 'caught'))} "
            f"| {percent(rate(near, arm, 'caught'))} | {percent(rate(far, arm, 'caught'))} "
            f"| {moved} | {count(rate(planted, arm, 'extra'))} "
            f"| {count(rate(clean, arm, 'extra'))} |"
        )
    lines += ["", "| Case | " + " | ".join(reviews.ARMS) + " |"]
    lines.append("|---" * (len(reviews.ARMS) + 1) + "|")
    for name, case in cases.items():
        cells = []
        for arm in reviews.ARMS:
            mine = [row for row in marks if row["group"] == name and row["arm"] == arm]
            if "site" in case:
                cells.append(f"{sum(row['caught'] for row in mine)}/{len(mine)} caught")
            else:
                cells.append(f"{sum(row['extra'] for row in mine)} findings in {len(mine)}")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join([*lines, "", *cost_table(rows)]) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score the saved reviews of the planted cases.")
    parser.add_argument("--rows", type=Path, default=reviews.PLANTED)
    parser.add_argument("--json", action="store_true", help="print each review's mark instead")
    args = parser.parse_args(argv)
    rows, cases = reviews.records(args.rows), reviews.load()
    if args.json:
        for row in rows:
            print(json.dumps(mark(row, cases[row["case"]]) | {"repeat": row["repeat"]}))
    else:
        print(planted_report(rows, cases), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
