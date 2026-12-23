from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from lovell import experiments
from lovell.config import FILENAME, Config, PinError
from lovell.diff import Diff
from lovell.gates import citations, claims, figures, knowledge, terms
from lovell.gates.block import proposed_policy
from lovell.report import Finding

PAPER = "paper"


@dataclass(frozen=True)
class Subject:
    gate: str
    folders: tuple[str, ...]
    path: str
    exists: Callable[[Path], bool]


def has_experiments(root: Path) -> bool:
    return any((root / experiments.EXPERIMENTS_DIR).glob("*/"))


def has_citations(root: Path) -> bool:
    return any(citations.read_citations(root, root / PAPER))


SUBJECTS = (
    Subject(
        "prereg",
        (experiments.EXPERIMENTS_DIR,),
        f"{experiments.EXPERIMENTS_DIR}/",
        has_experiments,
    ),
    Subject("claims", (PAPER, experiments.EXPERIMENTS_DIR), claims.MANIFEST, claims.has_claims),
    Subject("citations", (PAPER,), f"{PAPER}/", has_citations),
    Subject("figures", (PAPER,), f"{figures.FIGURES}/", figures.has_figures),
    Subject("terms", (PAPER,), terms.TERMS, terms.has_terms),
    Subject("knowledge", (knowledge.KNOWLEDGE,), f"{knowledge.KNOWLEDGE}/", knowledge.has_notes),
)


def has_files(root: Path, folders: tuple[str, ...]) -> bool:
    return any(path.is_file() for folder in folders for path in (root / folder).rglob("*"))


def enabled(config: Config) -> list[Subject]:
    return [subject for subject in SUBJECTS if getattr(config, subject.gate)]


def notes(diff: Diff, config: Config) -> list[Finding]:
    return [
        Finding(
            subject.gate,
            "nothing to check",
            f"if yours are elsewhere, move them there or set {subject.gate} = false",
            subject.path,
        )
        for subject in enabled(config)
        if not subject.exists(diff.root)
    ]


def run(diff: Diff, config: Config) -> list[Finding]:
    try:
        proposed = proposed_policy(diff) or config
    except PinError:
        return []
    return [
        Finding(
            subject.gate,
            f"nothing to check, {subject.path} is missing or empty",
            f"move yours there or set {subject.gate} = false",
            FILENAME,
        )
        for subject in enabled(config)
        if getattr(proposed, subject.gate) and not has_files(diff.root, subject.folders)
    ]
