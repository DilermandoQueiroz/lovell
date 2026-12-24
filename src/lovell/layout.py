import re
from collections.abc import Callable, Iterable
from pathlib import Path, PurePosixPath
from posixpath import join, normpath

from lovell.config import Config
from lovell.diff import git
from lovell.gates.citations import CITATION, COMMENT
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
    sources = {file: typeset(root, file) for file in files if file.suffix == ".tex"}
    documents = {file.parent for file, text in sources.items() if r"\documentclass" in text}
    loaded = set()
    for source, text in sources.items():
        names = [name.strip() for group in LIBRARIES.findall(text) for name in group.split(",")]
        for name in names:
            library = f"{name.removesuffix('.bib')}.bib"
            beside, top = normpath(join(source.parent, library)), normpath(library)
            if r"\documentclass" in text:
                loaded.add(beside if beside in libraries else top)
            else:
                loaded |= {beside, top, *(normpath(join(d, library)) for d in documents)}
    return loaded & libraries


def prose(root: Path, files: list[PurePosixPath], folder: str) -> tuple[bool, bool]:
    bodies = [
        typeset(root, file).rpartition(r"\begin{document}")[2].partition(r"\end{document}")[0]
        for file in files
        if file.suffix in TYPESET and file.is_relative_to(folder)
    ]
    keys = [
        key.strip() for body in bodies for keys in CITATION.findall(body) for key in keys.split(",")
    ]
    return bool(set(keys) - {"", "*"}), any(PROSE.search(body) for body in bodies)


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
    if absent(policy.bibliography):
        loaded = loaded_libraries(root, files)
        libraries = [str(file) for file in files if file.suffix == ".bib"]
        in_use = best(libraries, loaded.__contains__)
        found["bibliography"] = [] if paper.bibliography in in_use else in_use
    if absent(paper.figures_dir):
        found["figures_dir"] = figure_folders(files)
    return {key: paths for key, paths in found.items() if paths}
