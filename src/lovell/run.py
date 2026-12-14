import argparse
import os
import secrets
import shlex
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from lovell import diff, experiments, records


def error(message: str, code: int = 2) -> int:
    print(f"lovell: {message}", file=sys.stderr)
    return code


def prediction_at(root: Path, commit: str, name: str) -> str | None:
    try:
        readme = diff.git(root, "show", f"{commit}:{experiments.readme_path(name)}")
    except diff.GitError:
        return None
    return experiments.digest(readme)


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
        clean = not diff.git(
            root,
            "status",
            "--porcelain",
            "--untracked-files=normal",
            "--ignore-submodules=none",
            "--no-renames",
            "--",
            ".",
            f":(exclude){records.RUNS_DIR}/",
        )
    except (diff.GitError, OSError) as exc:
        return error(str(exc))
    prediction = prediction_at(root, commit, name) if name is not None else None
    env = None if args.seed is None else {**os.environ, "LOVELL_SEED": str(args.seed)}
    started = datetime.now(UTC).replace(microsecond=0)
    start = time.perf_counter()
    try:
        exit_code = subprocess.run(command, cwd=root, env=env).returncode
        if exit_code < 0:
            exit_code = 128 - exit_code
    except FileNotFoundError:
        exit_code = error(f"command not found: {command[0]}", 127)
    except OSError as exc:
        exit_code = error(str(exc), 126)
    seconds = time.perf_counter() - start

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
    )
    try:
        records.write(root, record)
    except OSError as exc:
        return error(str(exc))
    return exit_code
