import argparse
import sys
from importlib.resources import files
from pathlib import Path

from lovell import config, diff, experiments

START = "<!-- lovell:start -->"
END = "<!-- lovell:end -->"
BLOCK = files("lovell").joinpath("block.md").read_text(encoding="utf-8")
RESEARCH_BLOCK = files("lovell").joinpath("block_research.md").read_text(encoding="utf-8")
FULL_BLOCK = f"{BLOCK}\n{RESEARCH_BLOCK}"
COMMENTS_RULE = "- Added code has no comments or docstrings; names and structure explain it.\n"
POLICY = "comments = true\n"
RESEARCH_POLICY = "prereg = true\nclaims = true\ncitations = true\nfigures = true\n"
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
CLAIMS = """# One [[claim]] per number the paper reports, cited in main.tex as \\claim{<id>}.
# Each claim cites the ids of at least 3 clean runs from runs/ with distinct seeds,
# and states the mean of a metric the runs wrote to $LOVELL_METRICS, rounded as written.
#
# [[claim]]
# id = "cache-speedup"
# text = "Caching cuts median latency by 34% (3 seeds)."
# experiment = "cache-speedup"
# runs = ["20261214T210501Z-3f2a1c", "20261214T211002Z-a81b07", "20261214T211533Z-0c44de"]
# metric = "speedup"
# value = 34
"""
SCAFFOLD = {
    f"{experiments.EXPERIMENTS_DIR}/README.md": EXPERIMENTS_README,
    "paper/claims.toml": CLAIMS,
    "paper/main.tex": PAPER,
    "paper/references.bib": "",
}


class BlockError(Exception):
    pass


def uses_research(policy: config.Config) -> bool:
    return policy.prereg or policy.claims or policy.citations or policy.figures


def render_block(policy: config.Config, research: bool = False) -> str:
    block = BLOCK if policy.comments else BLOCK.replace(COMMENTS_RULE, "")
    return f"{block}\n{RESEARCH_BLOCK}" if research or uses_research(policy) else block


def with_block(text: str, block: str) -> str:
    wrapped = f"{START}\n{block}{END}"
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
        hint = "; add prereg, claims, citations and figures = true to it" if research else ""
        print(f"{config.FILENAME} exists, left unchanged{hint}")
        return
    create(root, config.FILENAME, POLICY + (RESEARCH_POLICY if research else ""))


def existing_policy(root: Path) -> config.Config | None:
    path = root / config.FILENAME
    return config.parse(path.read_bytes()) if path.exists() else None


def check_example(root: Path) -> str:
    pyproject = root / "pyproject.toml"
    if pyproject.exists() and "pytest" in pyproject.read_text(encoding="utf-8"):
        return "uv run pytest"
    return "make test"


def main(args: argparse.Namespace) -> int:
    try:
        root = Path(diff.git(Path.cwd(), "rev-parse", "--show-toplevel").strip())
        policy = existing_policy(root)
        written = POLICY + (RESEARCH_POLICY if args.research else "")
        effective = policy if policy is not None else config.parse(written.encode())
        agents = root / "AGENTS.md"
        text = agents.read_text(encoding="utf-8") if agents.exists() else ""
        updated = with_block(text, render_block(effective, args.research))
    except (diff.GitError, BlockError, config.ConfigError) as error:
        print(f"lovell: {error}", file=sys.stderr)
        return 2
    write_policy(root, args.research)
    agents.write_text(updated, encoding="utf-8")
    print("wrote the lovell block in AGENTS.md")
    create(root, "CLAUDE.md", "@AGENTS.md\n")
    if args.research:
        for name, content in SCAFFOLD.items():
            create(root, name, content)
    if policy is None or policy.check is None:
        example = check_example(root)
        print(
            f'{config.FILENAME} has no check; add check = "<the project\'s test command>",'
            f' for example check = "{example}"'
        )
    return 0
