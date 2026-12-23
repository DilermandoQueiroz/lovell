import json
from pathlib import Path

from lovell import experiments, records
from lovell.config import Config
from lovell.diff import Diff
from lovell.report import Finding

SUFFIXES = {".pdf", ".png", ".svg", ".jpg", ".jpeg", ".eps"}
SIDECAR = ".sources.json"
FIELDS = {"script", "runs", "experiment"}
FORMAT = '{"script": "<path>", "runs": ["<run id>", ...], "experiment": "<name>"}'


def sidecar(figure: Path) -> Path:
    return figure.with_name(figure.stem + SIDECAR)


def read_sources(path: Path) -> tuple[str, list[str], str | None]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"not valid JSON ({error.msg})") from error
    except (OSError, UnicodeError) as error:
        raise ValueError("unreadable") from error
    if not isinstance(data, dict) or not {"script", "runs"} <= set(data) <= FIELDS:
        raise ValueError("expected the fields ['runs', 'script'] and optionally 'experiment'")
    script, runs, experiment = data["script"], data["runs"], data.get("experiment")
    if (
        not isinstance(script, str)
        or not script
        or Path(script).is_absolute()
        or ".." in Path(script).parts
    ):
        raise ValueError("'script' must be a repository-relative path")
    if not isinstance(runs, list) or not all(
        isinstance(run, str) and records.ID_PATTERN.fullmatch(run) for run in runs
    ):
        raise ValueError("'runs' must be a list of valid run ids")
    if experiment is not None and (
        not isinstance(experiment, str) or not experiments.valid_name(experiment)
    ):
        raise ValueError("'experiment' must be a valid experiment name")
    return script, runs, experiment


def check_sources(root: Path, path: Path, records_dir: str) -> list[Finding]:
    name = path.relative_to(root).as_posix()
    try:
        script, runs, experiment = read_sources(path)
    except ValueError as error:
        return [
            Finding("figures", f"invalid sources sidecar ({error})", f"write {FORMAT}", name, 1)
        ]
    findings = []
    if not (root / script).is_file():
        cause = f"script '{script}' does not exist"
        fix = "commit the script that draws the figure or correct 'script'"
        findings.append(Finding("figures", cause, fix, name, 1))
    fix = "cite the clean, successful runs the figure plots"
    if not runs:
        findings.append(Finding("figures", "figure cites no runs", fix, name, 1))
    for run_id in dict.fromkeys(runs):
        try:
            record = records.read(root, run_id, records_dir)
        except records.RecordError as error:
            findings.append(Finding("figures", str(error), fix, name, 1))
            continue
        if not record.clean:
            findings.append(Finding("figures", f"run {run_id} used a dirty worktree", fix, name, 1))
        if experiment is not None and record.experiment != experiment:
            cause = f"run {run_id} is from experiment '{record.experiment}', not '{experiment}'"
            findings.append(Finding("figures", cause, fix, name, 1))
        if record.exit_code != 0:
            cause = f"run {run_id} failed with exit code {record.exit_code}"
            findings.append(Finding("figures", cause, fix, name, 1))
    return findings


def has_figures(root: Path, config: Config) -> bool:
    return any(
        path.suffix.lower() in SUFFIXES or path.name.endswith(SIDECAR)
        for path in (root / config.figures_dir).rglob("*")
        if path.is_file()
    )


def run(diff: Diff, config: Config) -> list[Finding]:
    directory = diff.root / config.figures_dir
    if not config.figures or not directory.is_dir():
        return []
    files = sorted(path for path in directory.rglob("*") if path.is_file())
    figures = [path for path in files if path.suffix.lower() in SUFFIXES]
    expected = {sidecar(figure) for figure in figures}
    findings = []
    for path in files:
        name = path.relative_to(diff.root).as_posix()
        if path in figures and not sidecar(path).is_file():
            fix = f"write {sidecar(path).name} next to it as {FORMAT}"
            findings.append(Finding("figures", "figure has no sources sidecar", fix, name, 1))
        elif path.name.endswith(SIDECAR) and path not in expected:
            fix = "delete the sidecar or restore its figure"
            findings.append(Finding("figures", "sidecar has no figure", fix, name, 1))
        elif path.name.endswith(SIDECAR):
            findings.extend(check_sources(diff.root, path, config.runs))
    return findings
