import argparse
import json
import os
import re
import sys
from importlib.resources import files
from pathlib import Path, PurePosixPath
from string import Template

from lovell import config, diff, layout

START = "<!-- lovell:start -->"
END = "<!-- lovell:end -->"
BLOCK = files("lovell").joinpath("block.md").read_text(encoding="utf-8")
RESEARCH_HEADING, *RESEARCH_RULES = re.split(
    r"<!-- (.+) -->\n",
    files("lovell").joinpath("block_research.md").read_text(encoding="utf-8"),
)
RESEARCH_GATES = ("prereg", "claims", "citations", "figures")
COMMENTS_RULE = "- Added code has no comments or docstrings; names and structure explain it.\n"
PIN = ".".join(config.running_version().split(".")[:2])
POLICY = f'lovell = "{PIN}"\ncomments = true\n'
RESEARCH_POLICY = "prereg = true\nclaims = true\ncitations = true\nfigures = true\n"
EXPERIMENTS_README = """# Experiments

One directory per experiment, named `[A-Za-z0-9._-]+`, with a `README.md` that holds a
SECTIONS section. Commit it before the first run, then run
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
PAPER_WORDS = {"claims": "claim", "citations": "natbib|references|bibliography"}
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
WORKFLOWS = ".github/workflows"
WORKFLOW = r"""name: lovell

on:
  pull_request:
  push:
    branches: [main]

jobs:
  lovell:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0
      - uses: astral-sh/setup-uv@v10.4.2
      - name: Run the lovell version the base pins
        env:
          BASE: origin/${{ github.base_ref || 'main' }}
        run: |
          pin="$( (git show "$BASE:lovell.toml" 2>/dev/null || cat lovell.toml) |
            sed -n "s/^lovell *= *[\"']\([0-9.]*\)[\"'].*/\1/p")"
          uvx --from "lovell${pin:+==$pin.*}" lovell check --base "$BASE"
"""
AGENT_FILES = (
    ".cursorrules",
    ".cursor/rules/",
    ".github/copilot-instructions.md",
    "GEMINI.md",
    ".windsurfrules",
)
NOT_CHECKS = ("setup", "install", "checkout", "lovell")
RUN = re.compile(r"^(\s*(?:-\s+)?)run:\s*(.*)$")


class BlockError(Exception):
    pass


def sections(policy: config.Config, space: str = " ") -> str:
    return f" and a{space}".join(f"`## {heading}`" for heading in policy.prediction)


def research_block(policy: config.Config) -> str:
    rules = "".join(
        rule
        for gates, rule in zip(RESEARCH_RULES[::2], RESEARCH_RULES[1::2], strict=True)
        if any(getattr(policy, gate) for gate in gates.split())
    )
    return Template(RESEARCH_HEADING + rules).substitute(
        experiments=policy.experiments,
        sections=sections(policy, "\n  "),
        runs=policy.runs,
        claims_manifest=policy.claims_manifest,
        bibliography=policy.bibliography,
    )


def uses_research(policy: config.Config) -> bool:
    return any(getattr(policy, gate) for gate in RESEARCH_GATES)


def render_block(policy: config.Config) -> str:
    block = BLOCK if policy.comments else BLOCK.replace(COMMENTS_RULE, "")
    return f"{block}\n{research_block(policy)}" if uses_research(policy) else block


FULL_BLOCK = render_block(config.Config(comments=True, **dict.fromkeys(RESEARCH_GATES, True)))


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


def write_policy(root: Path, policy: config.Config | None, research: bool) -> None:
    if policy is not None:
        add = (
            f"; set the gates you want ({', '.join(RESEARCH_GATES)}) to true in it,"
            " then run lovell init --research again"
        )
        hint = add if research and not uses_research(policy) else ""
        print(f"{config.FILENAME} exists, left unchanged{hint}")
        return
    create(root, config.FILENAME, POLICY + (RESEARCH_POLICY if research else ""))


def existing_policy(root: Path) -> config.Config | None:
    path = root / config.FILENAME
    return config.parse(path.read_bytes()) if path.exists() else None


def workflow_files(root: Path) -> list[Path]:
    folder = root / WORKFLOWS
    return sorted([*folder.glob("*.yml"), *folder.glob("*.yaml")])


def workflow_steps(text: str) -> list[list[str]]:
    steps: list[list[str]] = []
    for line in text.splitlines():
        if line.lstrip().startswith("- "):
            steps.append([])
        if steps:
            steps[-1].append(line)
    return steps


def indent(line: str) -> int:
    return len(line) - len(line.lstrip())


def step_commands(step: list[str]) -> list[str]:
    for index, line in enumerate(step):
        match = RUN.match(line)
        if match is None:
            continue
        value = match.group(2).strip()
        if value and value[0] not in "|>":
            return [value.strip("'\"")]
        key = len(match.group(1))
        body = [rest for rest in step[index + 1 :] if rest.strip()]
        block = []
        for rest in body:
            if indent(rest) <= key:
                break
            block.append(rest.strip())
        return block
    return []


def workflow_checks(root: Path) -> list[str]:
    commands: list[str] = []
    for path in workflow_files(root):
        for step in workflow_steps(path.read_text(encoding="utf-8")):
            if any(word in "\n".join(step).lower() for word in NOT_CHECKS):
                continue
            commands += [command for command in step_commands(step) if command not in commands]
    return commands


def package_checks(root: Path) -> list[str]:
    path = root / "package.json"
    if not path.exists():
        return []
    scripts = json.loads(path.read_text(encoding="utf-8")).get("scripts", {})
    if "test" not in scripts:
        return []
    if (root / "pnpm-lock.yaml").exists():
        return ["pnpm test"]
    if (root / "yarn.lock").exists():
        return ["yarn test"]
    return ["npm test"]


def has_target(path: Path, pattern: str) -> bool:
    return path.exists() and re.search(pattern, path.read_text(encoding="utf-8"), re.M) is not None


def make_checks(root: Path) -> list[str]:
    return ["make test"] if has_target(root / "Makefile", r"^test\s*:") else []


def just_checks(root: Path) -> list[str]:
    found = any(has_target(root / name, r"^test\b[^:=]*:") for name in ("justfile", "Justfile"))
    return ["just test"] if found else []


def tox_checks(root: Path) -> list[str]:
    return ["tox"] if (root / "tox.ini").exists() else []


def pytest_checks(root: Path) -> list[str]:
    pyproject = root / "pyproject.toml"
    if pyproject.exists() and "pytest" in pyproject.read_text(encoding="utf-8"):
        return ["uv run pytest"]
    return []


def check_example(root: Path) -> str:
    sources = (workflow_checks, package_checks, make_checks, just_checks, tox_checks, pytest_checks)
    for source in sources:
        commands = source(root)
        if commands:
            return " && ".join(commands)
    return "make test"


def suggest_check(root: Path) -> None:
    example = json.dumps(check_example(root))
    print(
        f'{config.FILENAME} has no check; add check = "<the project\'s test command>",'
        f" for example check = {example}"
    )


def warn_claude_md(root: Path) -> None:
    path = root / "CLAUDE.md"
    if "@AGENTS.md" in path.read_text(encoding="utf-8").splitlines():
        return
    print(
        "CLAUDE.md does not import AGENTS.md; Claude Code may not see the lovell block"
        " → make its first line @AGENTS.md"
    )


def list_agent_files(root: Path) -> None:
    for name in AGENT_FILES:
        if (root / name).exists():
            print(f"{name}: another agent instruction file; point it at AGENTS.md")


def report_found(policy: config.Config, found: dict[str, list[str]]) -> None:
    for key, paths in found.items():
        default = getattr(policy, key)
        if len(paths) == 1:
            choice = f'set {key} = "{paths[0]}" in {config.FILENAME}'
            other = f"or create {default} if it is something else"
        else:
            choice = f"set {key} to the right one in {config.FILENAME}"
            other = f"or create {default} if none is"
        print(f"found {', '.join(paths)} → {choice}, {other}")
    if found:
        print("then run lovell init --research again to write the rest")


def paper_template(policy: config.Config) -> str:
    library = PurePosixPath(policy.bibliography)
    cited = os.path.relpath(library.with_suffix(""), policy.paper)
    unread = [words for gate, words in PAPER_WORDS.items() if not getattr(policy, gate)]
    lines = PAPER.splitlines(keepends=True)
    text = "".join(line for line in lines if not any(re.search(words, line) for words in unread))
    text = text.replace("claims.toml", PurePosixPath(policy.claims_manifest).name)
    return text.replace("references.bib", library.name).replace("{references}", f"{{{cited}}}")


def scaffold(root: Path, policy: config.Config, found: dict[str, list[str]]) -> None:
    if policy.prereg and "experiments" not in found:
        readme = EXPERIMENTS_README.replace("SECTIONS", sections(policy))
        create(root, f"{policy.experiments}/README.md", readme)
    if "paper" in found:
        return
    if policy.claims:
        create(root, policy.claims_manifest, CLAIMS.replace("from runs/", f"from {policy.runs}/"))
    figures_inside = policy.figures_dir == config.Config(paper=policy.paper).figures_dir
    needs_paper = policy.claims or policy.citations or policy.terms
    if (needs_paper or policy.figures and figures_inside) and not any(
        (root / policy.paper).rglob("*.tex")
    ):
        create(root, f"{policy.paper}/main.tex", paper_template(policy))
    if policy.citations and "bibliography" not in found:
        create(root, policy.bibliography, "")


def write_workflow(root: Path) -> None:
    if any("lovell" in path.read_text(encoding="utf-8") for path in workflow_files(root)):
        return
    create(root, f"{WORKFLOWS}/lovell.yml", WORKFLOW)


def main(args: argparse.Namespace) -> int:
    try:
        root = Path(diff.git(Path.cwd(), "rev-parse", "--show-toplevel").strip())
        policy = existing_policy(root)
        written = POLICY + (RESEARCH_POLICY if args.research else "")
        effective = policy if policy is not None else config.parse(written.encode())
        agents = root / "AGENTS.md"
        text = agents.read_text(encoding="utf-8") if agents.exists() else ""
        updated = with_block(text, render_block(effective))
        found = layout.find(root, effective) if args.research else {}
    except (diff.GitError, BlockError, config.ConfigError) as error:
        print(f"lovell: {error}", file=sys.stderr)
        return 2
    write_policy(root, policy, args.research)
    agents.write_text(updated, encoding="utf-8")
    print("wrote the lovell block in AGENTS.md")
    create(root, "CLAUDE.md", "@AGENTS.md\n")
    warn_claude_md(root)
    list_agent_files(root)
    write_workflow(root)
    if args.research:
        report_found(effective, found)
        scaffold(root, effective, found)
    if policy is not None and policy.lovell is None:
        print(f'{config.FILENAME} pins no version; add lovell = "{PIN}"')
    if policy is None or policy.check is None:
        suggest_check(root)
    return 0
