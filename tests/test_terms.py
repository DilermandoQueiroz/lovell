import tomllib

import pytest
from conftest import write

from lovell import diff
from lovell.config import Config
from lovell.gates import terms

TERMS = "paper/terms.toml"
PAPER = "paper/sections/intro.tex"
GLOSSARY = '[[term]]\nname = "tie block"\ndefinition = "A group."\navoid = ["tie group"]\n'


def check(repo, enabled=True):
    return terms.run(diff.read(repo, "main"), Config(terms=enabled))


def causes(text, glossary=GLOSSARY):
    data = tomllib.loads(glossary)
    return [finding.cause for finding in terms.check({"paper.tex": text}, data)]


def test_no_paper_passes(repo):
    assert check(repo) == []


def test_disabled_gate_passes(repo):
    write(repo, {TERMS: GLOSSARY, PAPER: "A tie group.\n"})

    assert check(repo, enabled=False) == []


def test_a_forbidden_name_points_to_its_first_line(repo):
    write(repo, {TERMS: GLOSSARY, PAPER: "Intro.\nOne Tie\ngroup, another tie group.\n"})

    [finding] = check(repo)
    assert (finding.path, finding.line) == (PAPER, 2)
    assert "'tie group'" in finding.cause and "'tie block'" in finding.fix


@pytest.mark.parametrize(
    "text",
    [
        "% a tie group\n",
        "50\\% of \\verb|tie group| rows\n",
        "\\begin{verbatim}\ntie group\n\\end{verbatim}\n",
        "\\begin{lstlisting}\ntie group\n\\end{lstlisting}\n",
        "a tie grouping and a tie-group\n",
    ],
)
def test_a_name_outside_prose_is_not_forbidden(text):
    assert causes(text) == []


@pytest.mark.parametrize("content", ["[[term]\n", '[[term]]\navoid = "x"\n'])
def test_an_invalid_terms_file(repo, content):
    write(repo, {TERMS: content, PAPER: "Text.\n"})

    [finding] = check(repo)
    assert (finding.path, finding.line) == (TERMS, 1)
    assert "invalid terms file" in finding.cause
