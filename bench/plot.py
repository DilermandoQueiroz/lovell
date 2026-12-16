import argparse
import json
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

HERE = Path(__file__).parent
HISTORY = HERE / "history.jsonl"
OUTPUT = HERE / "evolution.svg"
ARM = "comments"
WIDTH, HEIGHT = 800, 520
LEFT, RIGHT, TOP, BOTTOM = 80, 56, 112, 64
MIN_SPAN = 0.2
STEPS = (0.01, 0.02, 0.025, 0.05, 0.1, 0.2, 0.25, 0.5, 1.0)
SURFACE = "#ffffff"
INK = "#191919"
MUTED = "#666666"
GRID = "#ececec"
SERIES = "#257de0"
FONT = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"


def load(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def caught(point: dict) -> float:
    targeted, gaps = point["layer_a"]["targeted"], point["layer_a"]["gaps"]
    flaws = targeted["total"] + gaps["total"]
    return targeted["caught"] / flaws if flaws else 0.0


def measured(point: dict, arm: str) -> float | None:
    layer_b = point.get("layer_b") or {}
    return (layer_b.get("arms") or {}).get(arm)


def frictions(points: list[dict], arm: str) -> list[tuple[float, bool]]:
    known = [measured(point, arm) for point in points]
    last = next((rate for rate in known if rate is not None), 0.0)
    placed = []
    for rate in known:
        if rate is not None:
            last = rate
        placed.append((last, rate is not None))
    return placed


def step(span: float) -> float:
    return next((size for size in STEPS if span / size <= 6), STEPS[-1])


def domain(values: list[float], floor: float | None = None) -> tuple[float, float, float]:
    low, high = min(values), max(values)
    if floor is not None:
        low = floor
    if high - low < MIN_SPAN:
        middle = (low + high) / 2
        low, high = max(0.0, middle - MIN_SPAN / 2), min(1.0, middle + MIN_SPAN / 2)
    size = step(high - low)
    start = math.floor(low / size + 1e-9) * size
    end = math.ceil(high / size - 1e-9) * size
    if start == low and start > 0:
        start -= size
    if end == high and end < 1:
        end += size
    return max(0.0, round(start, 6)), min(1.0, round(end, 6)), size


def ticks(low: float, high: float, size: float) -> list[float]:
    count = round((high - low) / size)
    return [round(low + index * size, 6) for index in range(count + 1)]


def scale(value: float, source: tuple[float, float], target: tuple[float, float]) -> float:
    (low, high), (start, end) = source, target
    if high == low:
        return (start + end) / 2
    return start + (value - low) / (high - low) * (end - start)


def percent(value: float) -> str:
    return f"{value * 100:.1f}".removesuffix(".0") + "%"


def text(x: float, y: float, content: str, **attributes: str) -> str:
    given = {key.replace("_", "-"): value for key, value in attributes.items()}
    style = {"fill": INK, "font-size": "12", **given}
    extra = " ".join(f"{key}={quoteattr(value)}" for key, value in style.items())
    return f'<text x="{x:.1f}" y="{y:.1f}" {extra}>{escape(content)}</text>'


def legend(missing: bool, x: float, y: float) -> list[str]:
    items = [
        (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{SERIES}"/>', "measured"),
        (
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{SERIES}" stroke="{SURFACE}" '
            f'stroke-width="2"/><circle cx="{x:.1f}" cy="{y:.1f}" r="10" fill="none" '
            f'stroke="{SERIES}" stroke-width="1.5"/>',
            "latest",
        ),
    ]
    if missing:
        items.append(
            (
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{SURFACE}" stroke="{SERIES}" '
                f'stroke-width="2"/>',
                "friction not re-measured: drawn at the last measured value",
            )
        )
    parts, offset = [], 0.0
    for mark, label in items:
        parts.append(f'<g transform="translate({offset:.1f} 0)">{mark}</g>')
        parts.append(text(x + offset + 14, y + 4, label, fill=MUTED))
        offset += 44 + 6.8 * len(label)
    return parts


def render(points: list[dict], arm: str = ARM) -> str:
    if not points:
        raise ValueError("no points to plot")
    placed = frictions(points, arm)
    ys = [caught(point) for point in points]
    xs = [x for x, _ in placed]
    x_low, x_high, x_size = domain(xs, floor=0.0)
    y_low, y_high, y_size = domain(ys)
    right, bottom = WIDTH - RIGHT, HEIGHT - BOTTOM

    def at(x: float, y: float) -> tuple[float, float]:
        return scale(x, (x_low, x_high), (LEFT, right)), scale(y, (y_low, y_high), (bottom, TOP))

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" font-family="{FONT}">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{SURFACE}"/>',
        text(LEFT, 30, "lovell over time", font_size="18", font_weight="600"),
        text(right, 30, corpora(points), fill=MUTED, text_anchor="end"),
        text(
            LEFT,
            50,
            f"Up is more planted flaws caught (layer A); left is fewer merged human pull "
            f"requests blocked (layer B, {arm} arm).",
            fill=MUTED,
        ),
    ]
    parts += legend(not all(known for _, known in placed), LEFT + 6, 76)
    for value in ticks(y_low, y_high, y_size):
        _, y = at(x_low, value)
        parts.append(f'<line x1="{LEFT}" y1="{y:.1f}" x2="{right}" y2="{y:.1f}" stroke="{GRID}"/>')
        parts.append(text(LEFT - 8, y + 4, percent(value), fill=MUTED, text_anchor="end"))
    for value in ticks(x_low, x_high, x_size):
        x, _ = at(value, y_low)
        parts.append(f'<line x1="{x:.1f}" y1="{TOP}" x2="{x:.1f}" y2="{bottom}" stroke="{GRID}"/>')
        parts.append(text(x, bottom + 18, percent(value), fill=MUTED, text_anchor="middle"))
    parts.append(
        f'<line x1="{LEFT}" y1="{bottom}" x2="{right}" y2="{bottom}" stroke="{MUTED}"/>'
        f'<line x1="{LEFT}" y1="{TOP}" x2="{LEFT}" y2="{bottom}" stroke="{MUTED}"/>'
    )
    parts.append(
        text(
            (LEFT + right) / 2,
            HEIGHT - 18,
            f"Friction: merged human pull requests blocked by lovell init's config ({arm})",
            text_anchor="middle",
        )
    )
    middle = (TOP + bottom) / 2
    parts.append(
        text(
            22,
            middle,
            "Layer A flaws caught",
            text_anchor="middle",
            transform=f"rotate(-90 22 {middle:.1f})",
        )
    )
    coordinates = [at(x, y) for x, y in zip(xs, ys, strict=True)]
    latest_x, latest_y = coordinates[-1]
    parts.append(
        f'<line x1="{LEFT}" y1="{latest_y:.1f}" x2="{right}" y2="{latest_y:.1f}" '
        f'stroke="{MUTED}" stroke-dasharray="4 4"/>'
    )
    parts.append(text(LEFT + 6, latest_y - 6, f"latest {percent(ys[-1])}", fill=MUTED))
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in coordinates)
    parts.append(
        f'<polyline points="{path}" fill="none" stroke="{SERIES}" stroke-width="2" '
        f'stroke-linejoin="round"/>'
    )
    for index, ((x, y), (_, known), point) in enumerate(
        zip(coordinates, placed, points, strict=True)
    ):
        latest = index == len(points) - 1
        fill = SERIES if known else SURFACE
        radius = 7 if latest else 5
        if latest:
            parts.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="none" stroke="{SERIES}" '
                f'stroke-width="1.5"/>'
            )
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius}" fill="{fill}" stroke="{SERIES}" '
            f'stroke-width="2"><title>{escape(tooltip(point, arm))}</title></circle>'
        )
        above = latest or index % 2 == (len(points) - 1) % 2
        anchor = "start" if x < LEFT + 60 else "end" if x > right - 60 else "middle"
        shift = {"start": -6, "end": 6, "middle": 0}[anchor]
        parts.append(
            text(
                x + shift,
                y - 16 if above else y + 24,
                point["label"],
                text_anchor=anchor,
                font_weight="600" if latest else "400",
            )
        )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def corpora(points: list[dict]) -> str:
    names = {point["layer_a"].get("corpus") for point in points}
    if len(names) == 1 and None not in names:
        return f"every version scored on cases {names.pop()}"
    return "versions scored on different cases: run record.py --rescore"


def tooltip(point: dict, arm: str) -> str:
    rate = measured(point, arm)
    friction = "not measured" if rate is None else percent(rate)
    return (
        f"{point['label']} ({point['commit']}): caught {percent(caught(point))}, {arm} {friction}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="plot", description="render the history as an SVG")
    parser.add_argument("--history", type=Path, default=HISTORY)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--arm", default=ARM, help="the layer B arm on the x axis")
    args = parser.parse_args(argv)
    args.output.write_text(render(load(args.history), args.arm), encoding="utf-8")
    print(args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
