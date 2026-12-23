import re
from collections.abc import Iterable
from pathlib import Path, PurePosixPath

from lovell.config import Config
from lovell.diff import git
from lovell.gates.figures import SUFFIXES

EXPERIMENTS = {"experiment", "experiments", "exp", "exps", "expeditions", "studies", "trials"}
PAPERS = {"article", "manuscript", "paper", "thesis"}
FIGURES = {"fig", "figs", "figures", "images", "img", "plots"}
TYPESET = {".tex", ".typ"}
PREDICTION = re.compile(r"^##\s.*(?:hypothes[ie]s|prediction)", re.IGNORECASE | re.MULTILINE)


def visible_files(root: Path) -> list[PurePosixPath]:
    listing = git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    names = (name for name in listing.split("\0") if name and (root / name).is_file())
    return [PurePosixPath(name) for name in sorted(set(names))]


def topmost(folders: Iterable[PurePosixPath]) -> list[str]:
    found = set(folders)
    return sorted(str(folder) for folder in found if not found.intersection(folder.parents))


def named(files: list[PurePosixPath], names: set[str]) -> set[PurePosixPath]:
    return {
        PurePosixPath(f.parts[0]) for f in files if f.parent.parts and f.parts[0].lower() in names
    }


def predicts(readme: Path) -> bool:
    return PREDICTION.search(readme.read_text(encoding="utf-8", errors="replace")) is not None


def experiment_folders(root: Path, files: list[PurePosixPath]) -> list[str]:
    holders = {
        file.parent.parent
        for file in files
        if file.name == "README.md" and len(file.parts) > 2 and predicts(root / file)
    }
    return topmost(holders | named(files, EXPERIMENTS))


def paper_folders(files: list[PurePosixPath]) -> list[str]:
    return topmost({f.parent for f in files if f.suffix in TYPESET} | named(files, PAPERS))


def figure_folders(files: list[PurePosixPath]) -> list[str]:
    return topmost(
        parent
        for file in files
        if file.suffix.lower() in SUFFIXES
        for parent in file.parents
        if parent.name.lower() in FIGURES
    )


def find(root: Path, policy: Config) -> dict[str, list[str]]:
    files = visible_files(root)

    def absent(path: str) -> bool:
        return not (root / path).exists()

    found = {}
    if absent(policy.experiments):
        found["experiments"] = experiment_folders(root, files)
    if absent(policy.paper):
        found["paper"] = paper_folders(files)
    paper = Config(paper=found["paper"][0]) if found.get("paper") else policy
    if absent(paper.bibliography):
        found["bibliography"] = [str(file) for file in files if file.suffix == ".bib"]
    if absent(paper.figures_dir):
        found["figures_dir"] = figure_folders(files)
    return {key: paths for key, paths in found.items() if paths}
