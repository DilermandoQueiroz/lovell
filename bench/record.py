import argparse
import datetime
import hashlib
import json
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
HISTORY = HERE / "history.jsonl"
FRICTION = HERE / "friction" / "results.json"
SHORT = 7

sys.path.insert(0, str(HERE / "gates"))

import runner  # noqa: E402


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()


def version() -> str:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return data["project"]["version"]


def corpus() -> str:
    digest = hashlib.sha256()
    for path in sorted(runner.CASES.glob("*/*/case.toml")):
        digest.update(path.relative_to(runner.CASES).as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()[:SHORT]


def layer_a(strict: bool = True) -> dict:
    cases = runner.discover()
    return {
        "corpus": corpus(),
        **runner.score([runner.evaluate(case, strict) for case in cases]),
    }


def install(commit: str, directory: Path) -> list[str]:
    source = directory / "source"
    source.mkdir()
    archive = subprocess.run(
        ["git", "archive", commit], cwd=ROOT, capture_output=True, check=True
    ).stdout
    subprocess.run(["tar", "-x", "-C", str(source)], input=archive, check=True)
    venv = directory / "venv"
    subprocess.run(["uv", "venv", "--quiet", str(venv)], check=True)
    python = venv / "bin" / "python"
    subprocess.run(
        ["uv", "pip", "install", "--quiet", "--python", str(python), str(source)], check=True
    )
    return [str(python)]


def rescore(history: Path) -> list[dict]:
    points = [json.loads(line) for line in history.read_text(encoding="utf-8").splitlines() if line]
    current = runner.PYTHON
    try:
        for entry in points:
            with tempfile.TemporaryDirectory() as directory:
                runner.PYTHON = install(entry["commit"], Path(directory))
                entry["layer_a"] = layer_a(strict=False)
    finally:
        runner.PYTHON = current
    history.write_text("".join(json.dumps(entry) + "\n" for entry in points), encoding="utf-8")
    return points


def blocked(pull: dict, arm: str) -> bool | None:
    outcome = pull["arms"].get(arm, {})
    if "error" in outcome or "findings" not in outcome:
        return None
    return bool(outcome["findings"])


def rates(results: dict) -> dict:
    arms = {}
    for arm in results["arms"]:
        outcomes = [blocked(pull, arm) for pull in results["pulls"]]
        replayed = [outcome for outcome in outcomes if outcome is not None]
        arms[arm] = round(sum(replayed) / len(replayed), 4) if replayed else None
    return {"commit": results["lovell"]["commit"][:SHORT], "arms": arms}


def layer_b(args: argparse.Namespace) -> dict | None:
    flagged = {"comments": args.comments, "budget-400": args.budget_400}
    if any(rate is not None for rate in flagged.values()):
        return {"commit": args.layer_b_commit, "arms": flagged}
    if args.friction.exists():
        return rates(json.loads(args.friction.read_text(encoding="utf-8")))
    return None


def point(args: argparse.Namespace) -> dict:
    return {
        "date": datetime.date.today().isoformat(),
        "version": version(),
        "commit": git("rev-parse", f"--short={SHORT}", "HEAD"),
        "label": args.label,
        "layer_a": layer_a(),
        "layer_b": layer_b(args),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="record", description="append a point to the history")
    parser.add_argument("--label", help="the version or milestone, e.g. v0.3.0")
    parser.add_argument(
        "--rescore", action="store_true", help="score every point again on the current cases"
    )
    parser.add_argument("--history", type=Path, default=HISTORY)
    parser.add_argument("--friction", type=Path, default=FRICTION, help="layer B results")
    parser.add_argument("--comments", type=float, help="block rate of the comments arm, 0 to 1")
    parser.add_argument("--budget-400", type=float, help="block rate of the budget-400 arm")
    parser.add_argument("--layer-b-commit", help="the lovell commit layer B was measured at")
    args = parser.parse_args(argv)
    if args.rescore:
        for entry in rescore(args.history):
            print(json.dumps({"label": entry["label"], "layer_a": entry["layer_a"]}))
        return 0
    if not args.label:
        parser.error("--label is required unless --rescore is given")
    entry = point(args)
    with args.history.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")
    print(json.dumps(entry))
    return 0


if __name__ == "__main__":
    sys.exit(main())
