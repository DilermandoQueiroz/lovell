import re
import tomllib
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from lovell import experiments, records
from lovell.config import Config
from lovell.diff import Diff
from lovell.report import Finding

MANIFEST = "paper/claims.toml"
CITATION = re.compile(r"(?:\{claim:|\\claim\{)([A-Za-z0-9._-]+)\}")
PAPER_SUFFIXES = {".md", ".tex", ".typ"}


@dataclass(frozen=True)
class Claim:
    id: str
    experiment: str
    runs: tuple[str, ...]
    metric: str | None = None
    value: Decimal | None = None


def read_measure(entry: dict, claim_id: str) -> tuple[str | None, Decimal | None]:
    metric = entry.get("metric")
    value = entry.get("value")
    if metric is None and value is None:
        return None, None
    if not isinstance(metric, str) or not metric:
        raise ValueError(f"claim '{claim_id}' needs a metric name with its value")
    if type(value) not in (int, Decimal) or not Decimal(value).is_finite():
        raise ValueError(f"claim '{claim_id}' needs a finite number as the value of '{metric}'")
    return metric, Decimal(value)


def read_claims(root: Path) -> dict[str, Claim]:
    with (root / MANIFEST).open("rb") as file:
        entries = tomllib.load(file, parse_float=Decimal).get("claim", [])
    if not isinstance(entries, list):
        raise ValueError("expected an array of [[claim]] tables")
    claims = {}
    for index, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            raise ValueError(f"claim {index} must be a table")
        claim_id = entry.get("id")
        name = entry.get("experiment")
        runs = entry.get("runs")
        if not isinstance(claim_id, str) or not experiments.NAME_PATTERN.fullmatch(claim_id):
            raise ValueError(f"claim {index} has an invalid id")
        if claim_id in claims:
            raise ValueError(f"duplicate claim id '{claim_id}'")
        if not isinstance(entry.get("text"), str):
            raise ValueError(f"claim '{claim_id}' needs a text string")
        if not isinstance(name, str) or not experiments.valid_name(name):
            raise ValueError(f"claim '{claim_id}' has an invalid experiment name")
        if not isinstance(runs, list) or not all(
            isinstance(run, str) and records.ID_PATTERN.fullmatch(run) for run in runs
        ):
            raise ValueError(f"claim '{claim_id}' needs a list of valid run ids")
        claims[claim_id] = Claim(claim_id, name, tuple(runs), *read_measure(entry, claim_id))
    return claims


def check_value(claim: Claim, measured: list[float]) -> list[Finding]:
    if claim.metric is None or claim.value is None:
        cause = f"claim '{claim.id}' names no metric"
        fix = "add the `metric` its runs record and the `value` the paper states"
        return [Finding("claims", cause, fix, MANIFEST, 1)]
    if not measured:
        return []
    mean = sum(map(Decimal, measured)) / len(measured)
    tolerance = Decimal(5).scaleb(claim.value.as_tuple().exponent - 1)
    if abs(mean - claim.value) <= tolerance:
        return []
    cause = (
        f"claim '{claim.id}' states {claim.metric} = {claim.value}"
        f" but its runs average {float(mean):.6g}"
    )
    fix = f"state the mean of the cited runs, rounded to the digits written in '{claim.id}'"
    return [Finding("claims", cause, fix, MANIFEST, 1)]


def check_evidence(root: Path, claim: Claim, required: int) -> list[Finding]:
    findings = []
    seeds = set()
    measured = []
    incomplete = False
    fix = f"cite a clean, successful run of '{claim.experiment}' for claim '{claim.id}'"
    for run_id in dict.fromkeys(claim.runs):
        path = records.relative_path(run_id)
        try:
            record = records.read(root, run_id)
        except records.RecordError as error:
            findings.append(Finding("claims", str(error), fix, path, 1))
            incomplete = True
            continue
        if record.seed is not None:
            seeds.add(record.seed)
        if record.experiment != claim.experiment:
            findings.append(Finding("claims", "run is from another experiment", fix, path, 1))
        if not record.clean:
            findings.append(Finding("claims", "run used a dirty worktree", fix, path, 1))
        if record.exit_code != 0:
            cause = f"run failed with exit code {record.exit_code}"
            findings.append(Finding("claims", cause, fix, path, 1))
        if claim.metric in record.metrics:
            measured.append(record.metrics[claim.metric])
        elif claim.metric is not None:
            incomplete = True
            cause = f"run did not record metric '{claim.metric}'"
            findings.append(
                Finding("claims", cause, f"write it to $LOVELL_METRICS; {fix}", path, 1)
            )
    findings.extend(check_value(claim, [] if incomplete else measured))
    if len(seeds) < required:
        cause = f"claim '{claim.id}' has fewer than {required} distinct, non-null seeds"
        runs = f"cite {required} clean, successful runs of '{claim.experiment}'"
        findings.append(Finding("claims", cause, f"{runs} with distinct seeds", MANIFEST, 1))
    return findings


def check_citations(root: Path, paper: Path, claims: dict[str, Claim]) -> list[Finding]:
    findings = []
    for file in sorted(paper.rglob("*")):
        if file.suffix not in PAPER_SUFFIXES or not file.is_file():
            continue
        path = file.relative_to(root).as_posix()
        try:
            lines = file.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            findings.append(
                Finding(
                    "claims", "paper file is unreadable", "restore readable UTF-8 text", path, 1
                )
            )
            continue
        for line, text in enumerate(lines, start=1):
            for claim_id in CITATION.findall(text):
                if claim_id not in claims:
                    findings.append(
                        Finding(
                            "claims",
                            f"unknown claim '{claim_id}'",
                            f"define the claim in {MANIFEST} or correct the citation",
                            path,
                            line,
                        )
                    )
    return findings


def has_claims(root: Path) -> bool:
    try:
        claims = read_claims(root)
    except (OSError, ValueError):
        return (root / MANIFEST).exists()
    return bool(claims or check_citations(root, root / "paper", claims))


def run(diff: Diff, config: Config) -> list[Finding]:
    paper = diff.root / "paper"
    if not config.claims or not paper.is_dir():
        return []
    try:
        claims = read_claims(diff.root)
    except (OSError, ValueError) as error:
        cause = error.strerror if isinstance(error, OSError) else str(error)
        return [
            Finding(
                "claims",
                f"invalid claims manifest ({cause})",
                "write valid claims TOML",
                MANIFEST,
                1,
            )
        ]
    findings = check_citations(diff.root, paper, claims)
    for claim in claims.values():
        findings.extend(check_evidence(diff.root, claim, config.seeds))
    return findings
