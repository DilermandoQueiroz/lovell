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


@pytest.mark.parametrize("acronym", ["SAE", "SAEs", "XYZ4"])
def test_an_unexpanded_acronym_is_flagged_once(acronym):
    stem = acronym.removesuffix("s")
    [cause] = causes(f"The {acronym} works.\nThe {acronym} again.\n", "")
    assert f"'{stem}'" in cause


@pytest.mark.parametrize(
    "text",
    [
        "A sparse auto-encoder (SAE) works, the SAE again.\n",
        "A sparse auto-encoder (SAEs) works, the SAE again.\n",
        "An SAE (sparse auto-encoder) works, the SAE again.\n",
        "We use a GPU and the MSE.\n",
        "We use the KLD here.\n",
        "Math $\\mathrm{SAE}$ and \\[ XYZ \\] and \\begin{align*} QRS \\end{align*}.\n",
        "See \\ref{sec:SAE}, \\label{XYZ}, \\citep[p.~2]{QRS} and \\begin{SAE}\\end{SAE}.\n",
        "The macro \\XYZ and % SAE in a comment\n",
    ],
)
def test_expanded_known_or_ignored_acronyms_pass(text):
    assert causes(text, "acronyms = ['KLD']\n" + GLOSSARY) == []


def test_a_term_name_is_a_known_acronym():
    assert causes("The QRS works.\n", '[[term]]\nname = "QRS"\navoid = []\n') == []


def test_a_definition_in_an_earlier_file_covers_later_files(repo):
    first = "paper/a.tex"
    write(repo, {first: "A sparse auto-encoder (SAE).\n", PAPER: "The SAE and the XYZ.\n"})

    [finding] = check(repo)
    assert (finding.path, finding.line, "'XYZ'" in finding.cause) == (PAPER, 1, True)


def test_the_built_in_list_has_at_most_50_acronyms():
    assert len(terms.COMMON) <= 50


@pytest.mark.parametrize("content", ["[[term]\n", '[[term]]\navoid = "x"\n', "acronyms = 1\n"])
def test_an_invalid_terms_file(repo, content):
    write(repo, {TERMS: content, PAPER: "Text.\n"})

    [finding] = check(repo)
    assert (finding.path, finding.line) == (TERMS, 1)
    assert "invalid terms file" in finding.cause
