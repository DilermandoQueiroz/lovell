import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass

SCHEMA_VERSION = 1


@dataclass(frozen=True)
class Finding:
    gate: str
    cause: str
    fix: str
    path: str | None = None
    line: int | None = None
    detail: str = ""


def location(finding: Finding) -> str:
    if finding.path is None:
        return ""
    if finding.line is None:
        return f"{finding.path} "
    return f"{finding.path}:{finding.line} "


def ok_text(command: str, notes: Sequence[Finding]) -> str:
    if not notes:
        return f"lovell {command}: ok"
    idle = ", ".join(f"{note.gate} ({note.path})" for note in notes)
    keys = ", ".join(dict.fromkeys(note.detail for note in notes))
    return (
        f"lovell {command}: ok, but nothing to check for {idle}"
        f" → if yours are elsewhere, set {keys} in lovell.toml, or turn the gate off"
    )


def as_text(findings: list[Finding], command: str = "check", notes: Sequence[Finding] = ()) -> str:
    if not findings:
        return ok_text(command, notes)
    lines = []
    for finding in findings:
        lines.append(f"{location(finding)}{finding.gate}: {finding.cause} → {finding.fix}")
        lines.extend(f"  {detail}" for detail in finding.detail.splitlines())
    return "\n".join(lines)


def as_json(findings: list[Finding], notes: Sequence[Finding] = ()) -> str:
    return json.dumps(
        {
            "version": SCHEMA_VERSION,
            "ok": not findings,
            "findings": [asdict(finding) for finding in findings],
            "notes": [asdict(note) for note in notes],
        }
    )


def error_json(message: str) -> str:
    return json.dumps({"version": SCHEMA_VERSION, "ok": False, "error": message, "findings": []})
