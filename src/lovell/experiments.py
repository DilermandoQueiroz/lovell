import hashlib
import re

EXPERIMENTS_DIR = "experiments"
NAME_PATTERN = re.compile(r"[A-Za-z0-9._-]+")
SECTIONS = ("Prediction", "Refuted if")
HEADING = re.compile(r"^##\s+(.*?)\s*$")


def valid_name(name: str) -> bool:
    return bool(NAME_PATTERN.fullmatch(name)) and name not in (".", "..")


def readme_path(name: str) -> str:
    return f"{EXPERIMENTS_DIR}/{name}/README.md"


def section_bodies(readme: str) -> dict[str, list[str]]:
    bodies: dict[str, list[str]] = {}
    current = None
    for line in readme.splitlines():
        if match := HEADING.match(line):
            current = match.group(1)
            bodies.setdefault(current, [])
        elif line.startswith("# "):
            current = None
        elif current is not None:
            bodies[current].append(line.rstrip())
    return bodies


def trimmed(lines: list[str]) -> str:
    return "\n".join(lines).strip("\n")


def prediction(readme: str) -> str | None:
    bodies = section_bodies(readme)
    texts = [trimmed(bodies.get(section, [])) for section in SECTIONS]
    if not all(texts):
        return None
    return "\n".join(f"{section}\n{text}" for section, text in zip(SECTIONS, texts, strict=True))


def digest(readme: str) -> str | None:
    text = prediction(readme)
    return None if text is None else hashlib.sha256(text.encode("utf-8")).hexdigest()
