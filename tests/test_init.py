import os
import subprocess
import tomllib
from pathlib import Path

import pytest
from conftest import commit, git, write
from test_lightness import CONTEXT_TOKEN_BUDGET, TOKENS_PER_WORD

from lovell.cli import main
from lovell.config import parse, running_version
from lovell.diff import read
from lovell.init import BLOCK, END, FULL_BLOCK, START, render_block

ROOT = Path(__file__).parent.parent
PIN = ".".join(running_version().split(".")[:2])


@pytest.fixture
def empty(repo: Path) -> Path:
    git(repo, "checkout", "--quiet", "--orphan", "fresh")
    git(repo, "rm", "--quiet", "-r", "--cached", ".")
    (repo / "app.py").unlink()
    git(repo, "branch", "--quiet", "-D", "main", "work")
    return repo


def block_of(text: str) -> str:
    return text[text.index(START) : text.index(END) + len(END)]


def test_a_fresh_repository_gets_config_block_and_claude_md(repo, capsys):
    assert main(["init"]) == 0

    assert tomllib.loads((repo / "lovell.toml").read_text(encoding="utf-8")) == {
        "lovell": PIN,
        "comments": True,
    }
    assert (repo / "AGENTS.md").read_text(encoding="utf-8") == f"{START}\n{BLOCK}{END}\n"
    assert (repo / "CLAUDE.md").read_text(encoding="utf-8") == "@AGENTS.md\n"


def test_existing_agents_md_keeps_its_content_and_gains_the_block(repo, capsys):
    write(repo, {"AGENTS.md": "# Project\n\nOur rules.\n", "CLAUDE.md": "custom\n"})

    main(["init"])

    agents = (repo / "AGENTS.md").read_text(encoding="utf-8")
    assert agents.startswith("# Project\n\nOur rules.\n\n")
    assert block_of(agents) == f"{START}\n{BLOCK}{END}"
    assert (repo / "CLAUDE.md").read_text(encoding="utf-8") == "custom\n"


def test_a_second_run_replaces_only_the_block(repo, capsys):
    write(repo, {"AGENTS.md": f"before\n\n{START}\nold text\n{END}\n\nafter\n"})

    main(["init"])
    main(["init"])

    agents = (repo / "AGENTS.md").read_text(encoding="utf-8")
    assert agents == f"before\n\n{START}\n{BLOCK}{END}\n\nafter\n"


def test_an_existing_lovell_toml_is_left_alone_and_init_exits_zero(repo, capsys):
    write(repo, {"lovell.toml": "budget = 10\n"})

    assert main(["init", "--research"]) == 0

    assert (repo / "lovell.toml").read_text(encoding="utf-8") == "budget = 10\n"
    assert "lovell.toml exists" in capsys.readouterr().out
    assert (repo / "AGENTS.md").exists()


def test_an_unterminated_block_is_an_error(repo, capsys):
    write(repo, {"AGENTS.md": f"{START}\nhalf a block\n"})

    assert main(["init"]) == 2
    assert END in capsys.readouterr().err


def test_research_enables_the_gates_and_scaffolds_experiments_and_paper(repo, capsys):
    assert main(["init", "--research"]) == 0

    settings = tomllib.loads((repo / "lovell.toml").read_text(encoding="utf-8"))
    assert settings == {
        "lovell": PIN,
        "comments": True,
        "prereg": True,
        "claims": True,
        "citations": True,
        "figures": True,
    }
    claims = (repo / "paper/claims.toml").read_text(encoding="utf-8")
    assert tomllib.loads(claims) == {}
    example = "\n".join(line.removeprefix("# ") for line in claims.splitlines())
    assert tomllib.loads(example[example.index("\n[[claim]]") :])["claim"][0]["id"]
    assert "\\newcommand{\\claim}[1]{}" in (repo / "paper/main.tex").read_text(encoding="utf-8")
    assert (repo / "paper/references.bib").read_text(encoding="utf-8") == ""
    assert not (repo / "paper/paper.md").exists()
    assert (repo / "experiments/README.md").is_file()
    assert [path.name for path in (repo / "experiments").iterdir()] == ["README.md"]


def test_research_scaffold_keeps_existing_files(repo, capsys):
    write(repo, {"paper/main.tex": "my paper\n"})

    main(["init", "--research"])

    assert (repo / "paper/main.tex").read_text(encoding="utf-8") == "my paper\n"


def test_a_repository_without_commits_diffs_against_nothing(empty):
    write(empty, {"one.py": "x = 1\n"})

    assert [change.path for change in read(empty).files] == ["one.py"]


@pytest.mark.parametrize("flags", [[], ["--research"]])
def test_init_then_check_passes_in_an_empty_repository(empty, capsys, flags):
    assert main(["init", *flags]) == 0
    assert main(["check"]) == 0


def test_plain_init_writes_only_the_engineering_block(repo, capsys):
    main(["init"])

    assert "### Research" not in (repo / "AGENTS.md").read_text(encoding="utf-8")


def test_research_init_writes_the_full_block(repo, capsys):
    main(["init", "--research"])

    agents = (repo / "AGENTS.md").read_text(encoding="utf-8")
    assert block_of(agents) == f"{START}\n{FULL_BLOCK}{END}"


@pytest.mark.parametrize("gate", ["prereg", "claims", "citations", "figures"])
def test_plain_init_keeps_the_research_block_when_the_policy_enables_a_research_gate(
    repo, capsys, gate
):
    policy = f"comments = true\n{gate} = true\n"
    write(repo, {"lovell.toml": policy})

    main(["init"])

    agents = (repo / "AGENTS.md").read_text(encoding="utf-8")
    assert "### Research" in agents
    assert block_of(agents) == f"{START}\n{render_block(parse(policy.encode()))}{END}"


@pytest.mark.parametrize("policy", ["comments = true\n", "comments = true\ncitations = true\n"])
def test_research_init_writes_the_block_of_the_policy_that_exists(repo, capsys, policy):
    write(repo, {"lovell.toml": policy, "paper/main.tex": "Text.\n"})

    main(["init", "--research"])

    agents = (repo / "AGENTS.md").read_text(encoding="utf-8")
    assert block_of(agents) == f"{START}\n{render_block(parse(policy.encode()))}{END}"
    assert main(["check"]) == 0


def test_research_init_says_to_run_again_once_the_gates_are_chosen(repo, capsys):
    write(repo, {"lovell.toml": "comments = true\n", "paper/main.tex": "Text.\n"})
    main(["init", "--research"])
    assert (
        "lovell.toml exists, left unchanged; set the gates you want"
        " (prereg, claims, citations, figures) to true in it,"
        " then run lovell init --research again\n"
    ) in capsys.readouterr().out

    write(repo, {"lovell.toml": "comments = true\ncitations = true\n"})
    main(["init", "--research"])

    assert "lovell.toml exists, left unchanged\n" in capsys.readouterr().out
    agents = (repo / "AGENTS.md").read_text(encoding="utf-8")
    assert "Every cited reference" in agents and "Every run goes through" not in agents


def test_init_leaves_out_the_comments_rule_when_the_policy_turns_comments_off(repo, capsys):
    write(repo, {"lovell.toml": "comments = false\n"})

    main(["init"])

    assert "no comments or docstrings" not in (repo / "AGENTS.md").read_text(encoding="utf-8")
    assert main(["check"]) == 0


def test_check_flags_a_block_left_stale_by_a_policy_change(repo, capsys):
    main(["init"])
    write(repo, {"lovell.toml": "comments = false\n"})
    capsys.readouterr()

    assert main(["check"]) == 1
    assert "AGENTS.md:1 block: the lovell block is out of date" in capsys.readouterr().out


def test_an_invalid_lovell_toml_is_an_error(repo, capsys):
    write(repo, {"lovell.toml": "unknown = 1\n"})

    assert main(["init"]) == 2
    assert "unknown key" in capsys.readouterr().err


def test_a_policy_without_check_gets_a_generic_example(repo, capsys):
    main(["init"])

    out = capsys.readouterr().out
    assert 'add check = "<the project\'s test command>"' in out
    assert 'for example check = "make test"' in out


def test_a_pytest_project_gets_uv_run_pytest_as_the_check_example(repo, capsys):
    write(repo, {"pyproject.toml": '[dependency-groups]\ndev = ["pytest"]\n'})

    main(["init"])

    assert 'for example check = "uv run pytest"' in capsys.readouterr().out


def test_a_policy_with_check_gets_no_hint(repo, capsys):
    write(repo, {"lovell.toml": 'check = "make test"\n'})

    main(["init"])

    assert "check =" not in capsys.readouterr().out


def test_the_block_fits_the_context_budget():
    assert len(FULL_BLOCK.split()) * TOKENS_PER_WORD < CONTEXT_TOKEN_BUDGET


def test_the_skill_is_the_block_with_frontmatter():
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    frontmatter, _, body = skill.removeprefix("---\n").partition("\n---\n\n")

    assert {line.split(":")[0] for line in frontmatter.splitlines()} == {"name", "description"}
    assert body == FULL_BLOCK


CI = """jobs:
  test:
    steps:
      - uses: actions/checkout@v4
      - name: Install dependencies
        run: pip install -e .
      - run: uvx lovell check
      - name: Test
        run: |
          pytest -q
          ruff check
      - run: "npm run lint"
"""


def example_of(out: str) -> str:
    return out.split("for example check = ")[1].splitlines()[0]


def test_the_check_example_comes_from_ci_run_steps(repo, capsys):
    write(repo, {".github/workflows/ci.yml": CI, "Makefile": "test:\n\tpytest\n"})

    main(["init"])

    assert example_of(capsys.readouterr().out) == '"pytest -q && ruff check && npm run lint"'


@pytest.mark.parametrize(
    ("files", "example"),
    [
        ({"package.json": '{"scripts": {"test": "jest"}}'}, "npm test"),
        ({"package.json": '{"scripts": {"test": "x"}}', "pnpm-lock.yaml": ""}, "pnpm test"),
        ({"package.json": '{"scripts": {"test": "x"}}', "yarn.lock": ""}, "yarn test"),
        ({"package.json": '{"scripts": {}}', "Makefile": "test:\n\tgo test\n"}, "make test"),
        ({"justfile": "test *args:\n  cargo test\n"}, "just test"),
        ({"tox.ini": "[tox]\n", "pyproject.toml": "pytest"}, "tox"),
    ],
)
def test_the_check_example_follows_the_project_tooling(repo, capsys, files, example):
    write(repo, files)

    main(["init"])

    assert example_of(capsys.readouterr().out) == f'"{example}"'


def test_a_claude_md_without_the_import_gets_a_warning_and_is_left_alone(repo, capsys):
    write(repo, {"CLAUDE.md": "Our Claude rules.\n"})

    main(["init"])

    assert (repo / "CLAUDE.md").read_text(encoding="utf-8") == "Our Claude rules.\n"
    assert (
        "CLAUDE.md does not import AGENTS.md; Claude Code may not see the lovell block"
        " → make its first line @AGENTS.md"
    ) in capsys.readouterr().out


def test_a_claude_md_that_imports_agents_md_gets_no_warning(repo, capsys):
    write(repo, {"CLAUDE.md": "@AGENTS.md\n\nMore rules.\n"})

    main(["init"])

    assert "CLAUDE.md does not import" not in capsys.readouterr().out


def test_other_agent_instruction_files_are_listed(repo, capsys):
    write(repo, {".cursor/rules/style.mdc": "x\n", "GEMINI.md": "x\n", ".windsurfrules": "x\n"})

    main(["init"])

    lines = capsys.readouterr().out.splitlines()
    assert [line for line in lines if "another agent instruction file" in line] == [
        ".cursor/rules/: another agent instruction file; point it at AGENTS.md",
        "GEMINI.md: another agent instruction file; point it at AGENTS.md",
        ".windsurfrules: another agent instruction file; point it at AGENTS.md",
    ]


def test_init_writes_a_lovell_workflow(repo, capsys):
    main(["init"])

    workflow = (repo / ".github/workflows/lovell.yml").read_text(encoding="utf-8")
    assert "fetch-depth: 0" in workflow
    assert "astral-sh/setup-uv" in workflow
    assert "BASE: origin/${{ github.base_ref || 'main' }}" in workflow
    assert "wrote .github/workflows/lovell.yml" in capsys.readouterr().out


def test_a_workflow_that_already_runs_lovell_is_kept_and_none_is_added(repo, capsys):
    write(repo, {".github/workflows/ci.yml": CI})

    main(["init"])

    assert [path.name for path in (repo / ".github/workflows").iterdir()] == ["ci.yml"]
    assert (repo / ".github/workflows/ci.yml").read_text(encoding="utf-8") == CI


def workflow_command(repo: Path, base: str) -> str:
    workflow = (repo / ".github/workflows/lovell.yml").read_text(encoding="utf-8")
    script = workflow.split("run: |\n", 1)[1]
    write(repo, {"bin/uvx": "#!/bin/sh\nprintf '%s\\n' \"$*\"\n"})
    (repo / "bin/uvx").chmod(0o755)
    env = {**os.environ, "BASE": base, "PATH": f"{repo / 'bin'}:{os.environ['PATH']}"}
    result = subprocess.run(
        ["bash", "-e", "-c", script], cwd=repo, env=env, capture_output=True, text=True, check=True
    )
    return result.stdout.strip()


def test_the_workflow_runs_the_version_the_adopting_change_pins(repo, capsys):
    main(["init"])

    assert workflow_command(repo, "main") == f"--from lovell=={PIN}.* lovell check --base main"


def test_the_workflow_runs_the_version_the_base_pins(repo, capsys):
    main(["init"])
    commit(repo, {"lovell.toml": 'lovell = "0.3"\n'})
    write(repo, {"lovell.toml": 'lovell = "0.4"\n'})

    assert workflow_command(repo, "work") == "--from lovell==0.3.* lovell check --base work"


def test_the_workflow_runs_the_latest_version_without_a_pin(repo, capsys):
    main(["init"])
    write(repo, {"lovell.toml": "comments = true\n"})

    assert workflow_command(repo, "main") == "--from lovell lovell check --base main"


def test_an_existing_policy_without_a_pin_gets_a_hint(repo, capsys):
    write(repo, {"lovell.toml": "comments = true\n"})

    main(["init"])

    assert f'lovell.toml pins no version; add lovell = "{PIN}"' in capsys.readouterr().out


def test_an_existing_policy_with_a_pin_gets_no_hint(repo, capsys):
    write(repo, {"lovell.toml": f'lovell = "{PIN}"\n'})

    main(["init"])

    assert "pins no version" not in capsys.readouterr().out
