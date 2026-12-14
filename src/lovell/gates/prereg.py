import re
from pathlib import Path

from lovell import experiments, records
from lovell.config import Config
from lovell.diff import Diff, GitError, git
from lovell.report import Finding

COMMIT_HASH = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")


def recorded_prediction(root: Path, record: records.Record, readme: str) -> str | None:
    if not COMMIT_HASH.fullmatch(record.commit):
        return None
    try:
        if git(root, "cat-file", "-t", record.commit).strip() == "commit":
            return experiments.digest(git(root, "show", f"{record.commit}:{readme}"))
    except GitError:
        return None
    return None


def check_record(root: Path, record: records.Record, changed: set[str]) -> Finding | None:
    name = record.experiment
    path = records.relative_path(record.id)
    fix = "replace this record with a new run from a commit containing the prediction"
    if name is None:
        return None
    if not experiments.valid_name(name):
        return Finding("prereg", "record has an invalid experiment name", fix, path, 1)
    if not record.prediction:
        return Finding("prereg", "run has no prediction", fix, path, 1)
    if path not in changed:
        return None
    prediction = recorded_prediction(root, record, experiments.readme_path(name))
    if prediction is None:
        return Finding("prereg", "prediction unavailable at the run commit", fix, path, 1)
    if prediction != record.prediction:
        return Finding("prereg", "record prediction does not match the run commit", fix, path, 1)
    return None


def check_experiment(directory: Path, first: records.Record | None) -> Finding | None:
    path = experiments.readme_path(directory.name)
    try:
        prediction = experiments.digest((directory / "README.md").read_text(encoding="utf-8"))
    except (OSError, UnicodeError):
        prediction = None
    if prediction is None:
        return Finding(
            "prereg",
            "experiment has no readable prediction",
            "write a README.md with nonempty ## Prediction and ## Refuted if sections",
            path,
            1,
        )
    if first is not None and first.prediction and prediction != first.prediction:
        return Finding(
            "prereg",
            f"prediction changed since the first run ({first.id})",
            "restore the original prediction or start a new experiment for the new prediction",
            path,
            1,
        )
    return None


def run(diff: Diff, config: Config) -> list[Finding]:
    directory = diff.root / experiments.EXPERIMENTS_DIR
    if not config.prereg:
        return []
    findings = []
    runs = []
    changed = {change.path for change in diff.files}
    for path in sorted((diff.root / records.RUNS_DIR).glob("*.json")):
        try:
            runs.append(records.read(diff.root, path.stem))
        except records.RecordError as error:
            findings.append(
                Finding(
                    "prereg",
                    str(error),
                    "restore a valid run record or record the run again",
                    records.relative_path(path.stem),
                    1,
                )
            )
    first_runs: dict[str, records.Record] = {}
    for record in sorted(runs, key=lambda record: (record.started, record.id)):
        if record.experiment is not None:
            first_runs.setdefault(record.experiment, record)
        if finding := check_record(diff.root, record, changed):
            findings.append(finding)
    present = {path.name for path in directory.glob("*/")}
    recorded = {name for name in first_runs if experiments.valid_name(name)}
    for name in sorted(present | recorded):
        if finding := check_experiment(directory / name, first_runs.get(name)):
            findings.append(finding)
    return findings
