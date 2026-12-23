import argparse
import json
import os
import secrets
import shlex
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from lovell import config, diff, experiments, records

METRICS = "LOVELL_METRICS"


def error(message: str, code: int = 2) -> int:
    print(f"lovell: {message}", file=sys.stderr)
    return code


def prediction_at(root: Path, commit: str, name: str, settings: config.Config) -> str | None:
    try:
        readme = diff.git(
            root, "show", f"{commit}:{experiments.readme_path(name, settings.experiments)}"
        )
    except diff.GitError:
        return None
    return experiments.digest(readme, settings.prediction)


def read_metrics(path: Path) -> dict[str, float]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise records.RecordError(f"{METRICS}: not valid JSON ({exc})") from exc
    if not isinstance(data, dict):
        raise records.RecordError(f"{METRICS}: expected a JSON object of metric names to numbers")
    records.check_metrics(data, METRICS)
    return data


def execute(command: list[str], root: Path, env: dict[str, str]) -> int:
    try:
        exit_code = subprocess.run(command, cwd=root, env=env).returncode
    except FileNotFoundError:
        return error(f"command not found: {command[0]}", 127)
    except OSError as exc:
        return error(str(exc), 126)
    return 128 - exit_code if exit_code < 0 else exit_code


def main(args: argparse.Namespace) -> int:
    command = args.argv[1:] if args.argv[:1] == ["--"] else args.argv
    if not command:
        return error("no command given")
    name = args.experiment
    if name is not None and not experiments.valid_name(name):
        return error(f"invalid experiment name: {name!r}")

    try:
        root_text, commit = (
            diff.git(Path.cwd(), "rev-parse", "--show-toplevel", "HEAD^{commit}")
            .rstrip("\n")
            .rsplit("\n", 1)
        )
        root = Path(root_text)
        settings = config.load_current(root)
        clean = not diff.git(
            root,
            "status",
            "--porcelain",
            "--untracked-files=normal",
            "--ignore-submodules=none",
            "--no-renames",
            "--",
            ".",
            f":(exclude){settings.runs}/",
        )
    except (config.ConfigError, diff.GitError, OSError) as exc:
        return error(str(exc))
    prediction = prediction_at(root, commit, name, settings) if name is not None else None
    seed = {} if args.seed is None else {"LOVELL_SEED": str(args.seed)}
    with tempfile.TemporaryDirectory(prefix="lovell-metrics-") as directory:
        metrics_path = Path(directory) / "metrics.json"
        env = {**os.environ, **seed, METRICS: str(metrics_path)}
        started = datetime.now(UTC).replace(microsecond=0)
        start = time.perf_counter()
        exit_code = execute(command, root, env)
        seconds = time.perf_counter() - start
        try:
            metrics, metrics_error = read_metrics(metrics_path), None
        except records.RecordError as exc:
            metrics, metrics_error = {}, str(exc)

    record = records.Record(
        id=f"{started:%Y%m%dT%H%M%SZ}-{secrets.token_hex(3)}",
        experiment=name,
        command=shlex.join(command),
        seed=args.seed,
        commit=commit,
        clean=clean,
        prediction=prediction,
        exit_code=exit_code,
        started=started.strftime("%Y-%m-%dT%H:%M:%SZ"),
        seconds=seconds,
        metrics=metrics,
    )
    try:
        records.write(root, record, settings.runs)
    except OSError as exc:
        return error(str(exc))
    return exit_code if metrics_error is None else error(metrics_error)
