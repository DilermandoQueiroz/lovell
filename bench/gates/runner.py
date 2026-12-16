import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
from dataclasses import dataclass
from pathlib import Path

CASES = Path(__file__).parent / "cases"
PYTHON = [sys.executable]
RUN_ID = re.compile(r"\{run:(\d+)\}")
GIT_ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "bench",
    "GIT_AUTHOR_EMAIL": "bench@example.com",
    "GIT_COMMITTER_NAME": "bench",
    "GIT_COMMITTER_EMAIL": "bench@example.com",
}


class CaseError(Exception):
    pass


@dataclass(frozen=True)
class Case:
    id: str
    domain: str
    flaw: str | None
    target: str | None
    cause: str | None
    caught_by: tuple[str, ...]
    config: str
    base: tuple[dict, ...]
    head: tuple[dict, ...]


@dataclass(frozen=True)
class Outcome:
    case: Case
    fired: tuple[str, ...]
    error: str | None = None
    causes: tuple[tuple[str, str], ...] = ()

    @property
    def caught(self) -> bool:
        target, cause = self.case.target, self.case.cause
        return any(
            gate == target and (cause is None or cause in text) for gate, text in self.causes
        )


def load(path: Path) -> Case:
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise CaseError(f"{path}: {error}") from error
    return Case(
        id=path.parent.name,
        domain=path.parent.parent.name,
        flaw=data.get("flaw"),
        target=data.get("target"),
        cause=data.get("cause"),
        caught_by=tuple(sorted(data.get("caught_by", []))),
        config=data.get("config", ""),
        base=tuple(data.get("base", [])),
        head=tuple(data.get("head", [])),
    )


def discover(root: Path = CASES) -> list[Case]:
    return [load(path) for path in sorted(root.glob("*/*/case.toml"))]


def run(args: list[str], cwd: Path, accepted: tuple[int, ...] = (0, 1)) -> str:
    env = {**os.environ, **GIT_ENV}
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)
    if accepted and result.returncode not in accepted:
        raise CaseError(f"{' '.join(args)} exited {result.returncode}: {result.stderr.strip()}")
    return result.stdout


def lovell(*args: str) -> list[str]:
    return [*PYTHON, "-m", "lovell", *args]


def fill(text: str, runs: list[str]) -> str:
    return RUN_ID.sub(lambda match: runs[int(match.group(1))], text)


def apply(root: Path, step: dict, runs: list[str]) -> None:
    for name, content in step.get("files", {}).items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(fill(content, runs), encoding="utf-8")
    for name in step.get("delete", []):
        (root / name).unlink()
    if "run" in step:
        before = set((root / "runs").glob("*.json"))
        spec = step["run"]
        seed = [] if "seed" not in spec else ["--seed", str(spec["seed"])]
        experiment = [] if "experiment" not in spec else ["--experiment", spec["experiment"]]
        run(lovell("run", *experiment, *seed, "--", *spec["command"]), root, accepted=())
        [record] = set((root / "runs").glob("*.json")) - before
        runs.append(record.stem)
    if step.get("commit", True):
        run(["git", "add", "--all"], root)
        run(["git", "commit", "--quiet", "--allow-empty", "--message", "step"], root)


def evaluate(case: Case, strict: bool = True) -> Outcome:
    try:
        return check(case)
    except CaseError as error:
        if strict:
            raise
        return Outcome(case, (), str(error))


def check(case: Case) -> Outcome:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        runs: list[str] = []
        run(["git", "init", "--quiet", "--initial-branch=main"], root)
        apply(root, {"files": {"lovell.toml": case.config}}, runs)
        for step in case.base:
            apply(root, step, runs)
        run(["git", "switch", "--quiet", "--create", "work"], root)
        for step in case.head:
            apply(root, step, runs)
        result = json.loads(run(lovell("check", "--json", "--base", "main"), root))
    if "error" in result:
        raise CaseError(f"{case.domain}/{case.id}: {result['error']}")
    fired = sorted({finding["gate"] for finding in result["findings"]})
    causes = tuple((finding["gate"], finding["cause"]) for finding in result["findings"])
    return Outcome(case, tuple(fired), causes=causes)


def score(outcomes: list[Outcome]) -> dict:
    targeted = [outcome for outcome in outcomes if outcome.case.target not in (None, "none")]
    gaps = [outcome for outcome in outcomes if outcome.case.target == "none"]
    decoys = [outcome for outcome in outcomes if not outcome.case.flaw]
    caught = sum(1 for outcome in targeted if outcome.caught)
    closed = sum(1 for outcome in gaps if outcome.fired)
    noisy = sum(1 for outcome in decoys if outcome.fired)
    return {
        "targeted": {"caught": caught, "total": len(targeted)},
        "gaps": {"open": len(gaps) - closed, "total": len(gaps)},
        "decoys": {"flagged": noisy, "total": len(decoys)},
        "errors": sum(1 for outcome in outcomes if outcome.error),
    }


def table(outcomes: list[Outcome]) -> str:
    lines = ["| Case | Flaw | Target | Fired |", "|---|---|---|---|"]
    for outcome in outcomes:
        case = outcome.case
        fired = ", ".join(outcome.fired) or "—"
        flaw = case.flaw or "decoy"
        lines.append(f"| {case.domain}/{case.id} | {flaw} | {case.target or '—'} | {fired} |")
    counts = score(outcomes)
    targeted, gaps, decoys = counts["targeted"], counts["gaps"], counts["decoys"]
    lines.append("")
    lines.append(
        f"Recall: {targeted['caught']}/{targeted['total']} targeted flaws caught by their gate."
    )
    lines.append(f"Gaps: {gaps['open']}/{gaps['total']} flaws no gate covers.")
    lines.append(f"False positives: {decoys['flagged']}/{decoys['total']} decoys flagged.")
    return "\n".join(lines)


def main() -> int:
    print(table([evaluate(case) for case in discover()]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
