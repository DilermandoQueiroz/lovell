import re
from collections.abc import Callable, Iterable
from pathlib import Path, PurePosixPath
from posixpath import join, normpath

from lovell.config import Config
from lovell.diff import git
from lovell.gates.citations import COMMENT, read_citations
from lovell.gates.figures import SUFFIXES

EXPERIMENTS = {"experiment", "experiments", "exp", "exps", "expeditions", "studies", "trials"}
PAPERS = {"article", "manuscript", "paper", "thesis"}
FIGURES = {"fig", "figs", "figures", "images", "img", "plots"}
TYPESET = {".tex", ".typ"}
PREDICTION = re.compile(r"^##\s.*(?:hypothes[ie]s|prediction)", re.IGNORECASE | re.MULTILINE)
LIBRARIES = re.compile(r"\\(?:bibliography|addbibresource)\s*(?:\[[^\]]*\]\s*)?\{([^}]*)\}")
PROSE = re.compile(r"^\s*[^\W\d_]", re.MULTILINE)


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


def typeset(root: Path, file: PurePosixPath) -> str:
    return COMMENT.sub("", (root / file).read_text(encoding="utf-8", errors="replace"))


def loaded_libraries(root: Path, files: list[PurePosixPath]) -> set[str]:
    libraries = {str(file) for file in files if file.suffix == ".bib"}
    sources = [file for file in files if file.suffix == ".tex"]
    folders = {".", *(str(file.parent) for file in sources)}
    loaded = set()
    for source in sources:
        for names in LIBRARIES.findall(typeset(root, source)):
            for name in names.split(","):
                library = f"{name.strip().removesuffix('.bib')}.bib"
                beside = {normpath(join(source.parent, library))}
                elsewhere = {normpath(join(folder, library)) for folder in folders}
                loaded |= beside & libraries or elsewhere & libraries
    return loaded


def prose(root: Path, files: list[PurePosixPath], folder: str) -> tuple[bool, bool]:
    _, cited = read_citations(root, root / folder)
    bodies = (
        typeset(root, file).rpartition(r"\begin{document}")[2]
        for file in files
        if file.suffix in TYPESET and file.is_relative_to(folder)
    )
    return bool(cited), any(PROSE.search(body) for body in bodies)


def best(paths: list[str], signal: Callable[[str], bool | tuple[bool, bool]]) -> list[str]:
    if len(paths) < 2:
        return paths
    signals = [signal(path) for path in paths]
    return [path for path, held in zip(paths, signals, strict=True) if held == max(signals)]


def find(root: Path, policy: Config) -> dict[str, list[str]]:
    files = visible_files(root)

    def absent(path: str) -> bool:
        return not (root / path).exists()

    found = {}
    if absent(policy.experiments):
        found["experiments"] = experiment_folders(root, files)
    if absent(policy.paper):
        found["paper"] = best(paper_folders(files), lambda folder: prose(root, files, folder))
    papers = found.get("paper", [])
    paper = Config(paper=papers[0]) if len(papers) == 1 else policy
    if absent(paper.bibliography):
        loaded = loaded_libraries(root, files)
        libraries = [str(file) for file in files if file.suffix == ".bib"]
        found["bibliography"] = best(libraries, loaded.__contains__)
    if absent(paper.figures_dir):
        found["figures_dir"] = figure_folders(files)
    return {key: paths for key, paths in found.items() if paths}
