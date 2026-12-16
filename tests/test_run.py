import os
import shlex
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

import pytest
from conftest import commit, git, write

from lovell import experiments, records
from lovell.cli import main

TRIVIAL_COMMAND = ["true"]


def read_run(repo):
    (path,) = (repo / "runs").glob("*.json")
    return records.read(repo, path.stem)


def test_run_records_command_from_root_with_seed(repo, monkeypatch, capfd):
    (repo / "sub").mkdir()
    monkeypatch.chdir(repo / "sub")
    command = [
        sys.executable,
        "-c",
        "import os, sys; print(os.getcwd()); print(os.environ['LOVELL_SEED'], file=sys.stderr)",
    ]

    assert main(["run", "--seed", "0", "--", *command]) == 0

    output = capfd.readouterr()
    assert output.out == f"{repo.resolve()}\n"
    assert output.err == "0\n"
    record = read_run(repo)
    assert record == records.Record(
        id=record.id,
        experiment=None,
        command=shlex.join(command),
        seed=0,
        commit=git(repo, "rev-parse", "HEAD").strip(),
        clean=True,
        prediction=None,
        exit_code=0,
        started=record.started,
        seconds=record.seconds,
        metrics={},
        version=2,
    )
    assert record.started.endswith("Z")
    assert record.id[:16] == datetime.fromisoformat(record.started).strftime("%Y%m%dT%H%M%SZ")
    assert record.seconds > 0


@pytest.mark.parametrize("change", ["tracked", "staged", "untracked", "ignored", "run record"])
def test_run_checks_tree_before_command(repo, change):
    commit(repo, {".gitignore": "ignored.txt\n"})
    if change in ("tracked", "staged"):
        write(repo, {"app.py": "changed\n"})
        if change == "staged":
            git(repo, "add", "app.py")
    elif change == "untracked":
        write(repo, {"untracked.txt": "new\n"})
    elif change == "ignored":
        write(repo, {"ignored.txt": "ignored\n"})
    else:
        write(repo, {"runs/previous.json": "{}\n"})

    command = [sys.executable, "-c", "from pathlib import Path; Path('new.txt').touch()"]
    assert main(["run", "--", *command]) == 0

    (path,) = (repo / "runs").glob("2*.json")
    assert records.read(repo, path.stem).clean is (change in ("ignored", "run record"))
    if change == "run record":
        assert (repo / "runs/previous.json").read_text() == "{}\n"


def test_run_digests_the_committed_prediction(repo):
    readme = "## Prediction\n\nFaster.\n\n## Refuted if\n\nSlower.\n"
    path = "experiments/speed/README.md"
    commit(repo, {path: readme})
    write(repo, {path: readme.replace("Faster.", "Unchanged.")})

    assert main(["run", "--experiment", "speed", "--", *TRIVIAL_COMMAND]) == 0

    record = read_run(repo)
    assert record.experiment == "speed"
    assert record.prediction == experiments.digest(readme)
    assert record.prediction is not None


@pytest.mark.parametrize(
    ("command", "code"),
    [([sys.executable, "-c", "raise SystemExit(7)"], 7), (["./missing-command"], 127)],
)
def test_run_records_failures(repo, command, code):
    assert main(["run", "--experiment", "missing", "--", *command]) == code

    record = read_run(repo)
    assert record.exit_code == code
    assert record.prediction is None


@pytest.mark.parametrize("case", ["outside git", "no commits", "invalid name", "empty command"])
def test_run_rejects_invalid_input(repo, monkeypatch, capsys, case):
    command = [sys.executable, "-c", "from pathlib import Path; Path('ran').touch()"]
    args = ["run", "--", *command]
    if case in ("outside git", "no commits"):
        directory = repo.parent / f"{repo.name}-other"
        directory.mkdir()
        monkeypatch.chdir(directory)
        if case == "no commits":
            git(directory, "init", "--quiet")
    elif case == "invalid name":
        args[1:1] = ["--experiment", ".."]
    else:
        args = ["run", "--"]

    assert main(args) == 2
    assert capsys.readouterr().err.startswith("lovell: ")
    assert not os.path.exists("runs")
    assert not os.path.exists("ran")


def metrics_command(code):
    return [sys.executable, "-c", f"import os; f = open(os.environ['LOVELL_METRICS'], 'w'); {code}"]


def test_run_records_the_metrics_the_command_writes(repo):
    command = metrics_command('f.write(\'{"loss": 0.25, "steps": 100}\')')

    assert main(["run", "--", *command]) == 0

    assert read_run(repo).metrics == {"loss": 0.25, "steps": 100}
    assert not any(Path(tempfile.gettempdir()).glob("lovell-metrics-*"))


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("f.write('{')", "not valid JSON"),
        ("f.write('[1]')", "a JSON object"),
        ('f.write(\'{"loss": "low"}\')', "metric 'loss' is not a finite number"),
        ("f.write('{\"loss\": NaN}')", "metric 'loss' is not a finite number"),
    ],
)
def test_run_with_invalid_metrics_records_none_and_fails(repo, capsys, code, message):
    assert main(["run", "--", *metrics_command(code)]) == 2

    assert message in capsys.readouterr().err
    record = read_run(repo)
    assert record.metrics == {}
    assert record.exit_code == 0


def test_run_overhead_stays_under_100_ms(repo):
    start = time.perf_counter()
    subprocess.run(TRIVIAL_COMMAND, check=True)
    baseline = time.perf_counter() - start

    start = time.perf_counter()
    assert main(["run", "--", *TRIVIAL_COMMAND]) == 0
    overhead = time.perf_counter() - start - baseline

    assert overhead < 0.100
