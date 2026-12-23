from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from lovell.config import FILENAME, Config, PinError, proposed
from lovell.diff import Diff
from lovell.gates import citations, claims, figures, knowledge, terms
from lovell.report import Finding


@dataclass(frozen=True)
class Subject:
    gate: str
    key: str
    folder_keys: tuple[str, ...]
    exists: Callable[[Path, Config], bool]
    file: str = ""

    def path(self, config: Config) -> str:
        value = getattr(config, self.key)
        return value if self.key == "claims_manifest" else f"{value}/{self.file}"


def has_experiments(root: Path, config: Config) -> bool:
    return any((root / config.experiments).glob("*/"))


SUBJECTS = (
    Subject("prereg", "experiments", ("experiments",), has_experiments),
    Subject("claims", "claims_manifest", ("paper", "experiments"), claims.has_claims),
    Subject("citations", "paper", ("paper",), citations.has_citations),
    Subject("figures", "figures_dir", ("paper",), figures.has_figures),
    Subject("terms", "paper", ("paper",), terms.has_terms, terms.TERMS),
    Subject("knowledge", "knowledge_dir", ("knowledge_dir",), knowledge.has_notes),
)


def has_files(root: Path, folders: list[str]) -> bool:
    return any(path.is_file() for folder in folders for path in (root / folder).rglob("*"))


def folders(subject: Subject, config: Config) -> list[str]:
    if subject.gate == "figures" and config.figures_dir != Config(paper=config.paper).figures_dir:
        return [config.figures_dir]
    return [getattr(config, key) for key in subject.folder_keys]


def idle(root: Path, config: Config) -> list[Subject]:
    return [
        subject
        for subject in SUBJECTS
        if getattr(config, subject.gate) and not subject.exists(root, config)
    ]


def no_experiments(config: Config) -> Finding:
    headings = " and ".join(f"## {heading}" for heading in config.prediction)
    return Finding(
        "prereg",
        f"no experiment has a prediction, {config.experiments}/ holds no <name>/README.md",
        f"give each experiment a directory whose README.md holds {headings}",
        FILENAME,
    )


def notes(diff: Diff, config: Config) -> list[Finding]:
    return [
        Finding(
            subject.gate,
            "nothing to check",
            f"if yours are elsewhere, set {subject.key} in {FILENAME} or {subject.gate} = false",
            subject.path(config),
            detail=subject.key,
        )
        for subject in idle(diff.root, config)
    ]


def run(diff: Diff, config: Config) -> list[Finding]:
    try:
        change = proposed(diff.root) or config
    except PinError:
        return []
    findings = []
    for subject in idle(diff.root, config):
        searched = folders(subject, config)
        if not getattr(change, subject.gate):
            continue
        if has_files(diff.root, searched):
            if subject.gate == "prereg" and config.experiments != Config().experiments:
                findings.append(no_experiments(config))
            continue
        key = "figures_dir" if searched == [config.figures_dir] else subject.folder_keys[0]
        cause = f"nothing to check, {subject.path(config)} is missing or empty"
        fix = f'set {key} = "<your folder>" or {subject.gate} = false'
        findings.append(Finding(subject.gate, cause, fix, FILENAME))
    return findings
