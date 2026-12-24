from pathlib import Path

import pytest
from conftest import commit, write

from lovell.config import Config
from lovell.diff import read
from lovell.gates import block
from lovell.init import BLOCK, COMMENTS_RULE, END, FULL_BLOCK, START, render_block

ROOT = Path(__file__).parent.parent


def run(root: Path, config: Config) -> list[str]:
    findings = block.run(read(root), config)
    return [f"{f.path}:{f.line} {f.gate}: {f.cause} → {f.fix}" for f in findings]


def test_the_block_holds_the_comments_rule():
    assert COMMENTS_RULE in BLOCK


def test_the_comments_rule_appears_only_when_the_comments_gate_is_on():
    assert COMMENTS_RULE in render_block(Config(comments=True))
    assert COMMENTS_RULE not in render_block(Config())


RULES = {
    "prediction": "- The prediction comes first: `experiments/<name>/README.md` has a",
    "runs": "- Every run goes through `uvx lovell run",
    "claims": "- Every claim in `paper/claims.toml`",
    "metrics": "- A run writes its results as JSON",
    "references": "- Every cited reference is in `paper/references.bib`",
    "refuted": "- A refuted prediction is reported, not rewritten.",
}


@pytest.mark.parametrize(
    ("gates", "rules"),
    [
        (["prereg"], ["prediction", "runs", "refuted"]),
        (["claims"], ["runs", "claims", "metrics"]),
        (["citations"], ["references"]),
        (["figures"], ["runs"]),
        (["prereg", "citations"], ["prediction", "runs", "references", "refuted"]),
        (["prereg", "claims", "citations", "figures"], list(RULES)),
    ],
)
def test_the_research_rules_follow_the_research_gates(gates, rules):
    block = render_block(Config(comments=True, **dict.fromkeys(gates, True)))

    assert block.startswith(f"{BLOCK}\n### Research\n\n- ")
    research = block.removeprefix(BLOCK)
    assert [name for name, start in RULES.items() if start in research] == rules
    assert research.count("\n- ") == len(rules)
    assert "<!--" not in block


def test_the_research_section_needs_a_research_gate():
    assert "### Research" not in render_block(Config(comments=True, terms=True, knowledge=True))


def test_the_full_block_does_not_change():
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    everything = Config(comments=True, prereg=True, claims=True, citations=True, figures=True)

    assert skill.endswith(f"\n---\n\n{render_block(everything)}")


def test_a_full_block_is_out_of_date_when_some_gates_are_off(repo):
    write(repo, {"AGENTS.md": f"{START}\n{FULL_BLOCK}{END}\n"})
    policy = Config(comments=True, citations=True)

    assert run(repo, policy) == [
        "AGENTS.md:1 block: the lovell block is out of date → run uvx lovell init"
    ]

    write(repo, {"AGENTS.md": f"{START}\n{render_block(policy)}{END}\n"})
    assert run(repo, policy) == []


def test_a_current_block_passes(repo):
    write(repo, {"AGENTS.md": f"intro\n\n{START}\n{render_block(Config())}{END}\n"})

    assert run(repo, Config()) == []


def test_a_block_that_contradicts_the_policy_is_out_of_date(repo):
    write(repo, {"AGENTS.md": f"intro\n\n{START}\n{BLOCK}{END}\n"})

    assert run(repo, Config()) == [
        "AGENTS.md:3 block: the lovell block is out of date → run uvx lovell init"
    ]


def test_a_block_without_an_end_marker_is_reported(repo):
    write(repo, {"AGENTS.md": f"{START}\nhalf a block\n"})

    assert run(repo, Config()) == [f"AGENTS.md:1 block: {START} has no {END} → add {END}"]


def test_an_agents_md_without_the_block_passes(repo):
    commit(repo, {"AGENTS.md": "# project\n"})

    assert run(repo, Config()) == []


def test_lovells_own_agents_md_has_no_block():
    assert START not in (ROOT / "AGENTS.md").read_text(encoding="utf-8")


def test_a_block_that_matches_the_policy_the_change_proposes_passes(repo):
    write(
        repo,
        {
            "lovell.toml": "comments = false\n",
            "AGENTS.md": f"{START}\n{render_block(Config())}{END}\n",
        },
    )

    assert run(repo, Config(comments=True)) == []


def test_a_change_that_moves_the_pin_leaves_its_block_to_the_version_it_pins(repo):
    block = f"{START}\nthe next version's block\n{END}\n"
    write(repo, {"lovell.toml": 'lovell = "999.0"\n', "AGENTS.md": block})

    assert run(repo, Config()) == []


def test_an_invalid_pin_does_not_hide_an_outdated_block(repo):
    write(repo, {"lovell.toml": 'lovell = "next"\n', "AGENTS.md": f"{START}\nold\n{END}\n"})

    assert run(repo, Config()) == [
        "AGENTS.md:1 block: the lovell block is out of date → run uvx lovell init"
    ]
