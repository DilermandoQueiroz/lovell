import json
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


def as_text(findings: list[Finding], command: str = "check") -> str:
    if not findings:
        return f"lovell {command}: ok"
    lines = []
    for finding in findings:
        lines.append(f"{location(finding)}{finding.gate}: {finding.cause} → {finding.fix}")
        lines.extend(f"  {detail}" for detail in finding.detail.splitlines())
    return "\n".join(lines)


def as_json(findings: list[Finding]) -> str:
    return json.dumps(
        {
            "version": SCHEMA_VERSION,
            "ok": not findings,
            "findings": [asdict(finding) for finding in findings],
        }
    )


def error_json(message: str) -> str:
    return json.dumps({"version": SCHEMA_VERSION, "ok": False, "error": message, "findings": []})
