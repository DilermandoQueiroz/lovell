import json

import pytest
from conftest import commit, git, write
from test_prereg import PREDICTION

from lovell import diff
from lovell.cli import main
from lovell.config import Config
from lovell.gates import idle

GATES = ("prereg", "claims", "citations", "figures", "terms", "knowledge")
POLICY = "".join(f"{gate} = true\n" for gate in GATES)
FOLDER_KEY = {
    "prereg": "experiments",
    "claims": "paper",
    "citations": "paper",
    "figures": "paper",
    "terms": "paper",
    "knowledge": "knowledge_dir",
}
LOOKED_IN = {
    "prereg": "experiments/",
    "claims": "paper/claims.toml",
    "citations": "paper/",
    "figures": "paper/figures/",
    "terms": "paper/terms.toml",
    "knowledge": "knowledge/",
}
EMPTY = {
    "experiments/README.md": "# Experiments\n",
    "paper/main.tex": "Text.\n",
    "paper/claims.toml": "",
    "knowledge/index.md": "# Knowledge\n",
}
FILLED = {
    "prereg": {"experiments/cache/README.md": PREDICTION},
    "claims": {"paper/main.tex": "\\claim{cache}\n"},
    "citations": {"paper/main.tex": "\\cite{known}\n"},
    "figures": {"paper/figures/a.pdf": b"%PDF"},
    "terms": {"paper/terms.toml": '[[term]]\nname = "tie block"\n'},
    "knowledge": {"knowledge/cache.md": "---\ntype: concept\n---\n"},
}


def adopt(repo, files, policy=POLICY):
    git(repo, "switch", "--quiet", "main")
    commit(repo, {"lovell.toml": policy, **files})
    git(repo, "switch", "--quiet", "work")
    git(repo, "merge", "--quiet", "main")


def noted(repo, gate):
    return idle.notes(diff.read(repo, "main"), Config(**{gate: True}))


def test_other_folder_names_fail_every_research_gate_that_is_on(repo, capsys):
    adopt(repo, {"trials/README.md": "None.\n", "manuscript/main.tex": "\\cite{missing}\n"})

    assert main(["check"]) == 1
    assert capsys.readouterr().out.splitlines() == [
        f"lovell.toml {gate}: nothing to check, {LOOKED_IN[gate]} is missing or empty"
        f' → set {FOLDER_KEY[gate]} = "<your folder>" or {gate} = false'
        for gate in GATES
    ]


def test_a_folder_without_files_counts_as_missing(repo):
    (repo / "knowledge/drafts").mkdir(parents=True)

    [finding] = idle.run(diff.read(repo, "main"), Config(knowledge=True))
    assert (finding.gate, finding.path) == ("knowledge", "lovell.toml")


def test_claims_wait_for_a_paper_when_there_are_experiments(repo, capsys):
    adopt(repo, FILLED["prereg"], "prereg = true\nclaims = true\n")

    assert main(["check"]) == 0
    assert "nothing to check for claims (paper/claims.toml)" in capsys.readouterr().out


def test_gates_that_are_off_are_not_mentioned(repo, capsys):
    adopt(repo, {}, "comments = true\n")

    assert main(["check"]) == 0
    assert capsys.readouterr().out == "lovell check: ok\n"


def test_folders_with_nothing_to_check_yet_pass_and_are_named(repo, capsys):
    adopt(repo, EMPTY)

    assert main(["check"]) == 0
    named = ", ".join(f"{gate} ({path})" for gate, path in LOOKED_IN.items())
    assert capsys.readouterr().out == (
        f"lovell check: ok, but nothing to check for {named}"
        " → if yours are elsewhere, set experiments, claims_manifest, paper, figures_dir,"
        " knowledge_dir in lovell.toml, or turn the gate off\n"
    )


def test_json_carries_the_notes_beside_the_findings(repo, capsys):
    adopt(repo, EMPTY)

    assert main(["check", "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert (result["ok"], result["findings"]) == (True, [])
    assert {note["gate"]: note["path"] for note in result["notes"]} == LOOKED_IN


@pytest.mark.parametrize("gate", GATES)
def test_a_gate_with_something_to_check_is_not_noted(repo, gate):
    write(repo, EMPTY)
    assert [note.gate for note in noted(repo, gate)] == [gate]

    write(repo, FILLED[gate])
    assert noted(repo, gate) == []


def test_a_fresh_clone_of_the_scaffold_still_passes(repo, tmp_path_factory, monkeypatch, capsys):
    main(["init", "--research"])
    commit(repo, {})
    clone = tmp_path_factory.mktemp("clone") / "repo"
    git(repo, "clone", "--quiet", str(repo), str(clone))
    monkeypatch.chdir(clone)
    capsys.readouterr()

    assert main(["check"]) == 0
    assert "nothing to check for prereg (experiments/)" in capsys.readouterr().out


def test_a_change_can_turn_off_a_gate_that_checks_nothing(repo, capsys):
    adopt(repo, {}, "prereg = true\n")
    write(repo, {"lovell.toml": "prereg = false\n"})

    assert main(["check"]) == 0
    assert "nothing to check for prereg (experiments/)" in capsys.readouterr().out


def test_a_change_that_moves_the_pin_is_left_to_the_version_it_pins(repo, capsys):
    adopt(repo, {}, "prereg = true\n")
    write(repo, {"lovell.toml": 'lovell = "999.0"\nfuture = "trials"\n'})

    assert main(["check"]) == 0
    assert "nothing to check for prereg (experiments/)" in capsys.readouterr().out
