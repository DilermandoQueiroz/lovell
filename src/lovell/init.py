import argparse
import sys
from importlib.resources import files
from pathlib import Path

from lovell import config, diff, experiments

START = "<!-- lovell:start -->"
END = "<!-- lovell:end -->"
BLOCK = files("lovell").joinpath("block.md").read_text(encoding="utf-8")
POLICY = "comments = true\n"
RESEARCH_POLICY = "prereg = true\nclaims = true\ncitations = true\n"
EXPERIMENTS_README = """# Experiments

One directory per experiment, named `[A-Za-z0-9._-]+`, with a `README.md` that holds a
`## Prediction` and a `## Refuted if` section. Commit it before the first run, then run
with `uvx lovell run --experiment <name> --seed <n> -- <command>`.
"""
PAPER = r"""\documentclass{article}
\usepackage[numbers]{natbib}
\newcommand{\claim}[1]{}

% Every number cites its claim from claims.toml as \claim{<id>}.
% Every reference comes from references.bib, cited with \citep or \citet, and has a doi or eprint.

\title{Title}
\begin{document}
\maketitle

\bibliographystyle{plainnat}
\bibliography{references}
\end{document}
"""
SCAFFOLD = {
    f"{experiments.EXPERIMENTS_DIR}/README.md": EXPERIMENTS_README,
    "paper/claims.toml": "",
    "paper/main.tex": PAPER,
    "paper/references.bib": "",
}


class BlockError(Exception):
    pass


def with_block(text: str) -> str:
    wrapped = f"{START}\n{BLOCK}{END}"
    start = text.find(START)
    if start == -1:
        return f"{text.rstrip()}\n\n{wrapped}\n" if text.strip() else f"{wrapped}\n"
    end = text.find(END, start)
    if end == -1:
        raise BlockError(f"AGENTS.md: {START} has no {END}; add it or remove the start marker")
    return text[:start] + wrapped + text[end + len(END) :]


def create(root: Path, name: str, content: str) -> None:
    path = root / name
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"wrote {name}")


def write_policy(root: Path, research: bool) -> None:
    if (root / config.FILENAME).exists():
        hint = "; add prereg, claims and citations = true to it" if research else ""
        print(f"{config.FILENAME} exists, left unchanged{hint}")
        return
    create(root, config.FILENAME, POLICY + (RESEARCH_POLICY if research else ""))


def main(args: argparse.Namespace) -> int:
    try:
        root = Path(diff.git(Path.cwd(), "rev-parse", "--show-toplevel").strip())
        agents = root / "AGENTS.md"
        updated = with_block(agents.read_text(encoding="utf-8") if agents.exists() else "")
    except (diff.GitError, BlockError) as error:
        print(f"lovell: {error}", file=sys.stderr)
        return 2
    write_policy(root, args.research)
    agents.write_text(updated, encoding="utf-8")
    print("wrote the lovell block in AGENTS.md")
    create(root, "CLAUDE.md", "@AGENTS.md\n")
    if args.research:
        for name, content in SCAFFOLD.items():
            create(root, name, content)
    return 0
