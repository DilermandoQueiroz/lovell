import pytest
from conftest import write

from lovell import diff
from lovell.config import Config
from lovell.gates import citations

BIBLIOGRAPHY = "paper/references.bib"
PAPER = "paper/sections/intro.tex"
ENTRY = "@article{known,\n  title = {Known},\n  doi = {10.1000/known},\n}\n"


def check(repo, enabled=True):
    return citations.run(diff.read(repo, "main"), Config(citations=enabled))


def test_no_paper_passes(repo):
    assert check(repo) == []


def test_disabled_gate_passes(repo):
    write(repo, {PAPER: "\\cite{missing}\n"})

    assert check(repo, enabled=False) == []


def test_a_paper_without_citations_needs_no_bibliography(repo):
    write(repo, {PAPER: "Text \\nocite{*}\n"})

    assert check(repo) == []


@pytest.mark.parametrize(
    "citation",
    [
        "\\cite{known,missing}",
        "\\citep[see][p.~3]{ known , missing }",
        "\\citet*{missing}",
        "\\citealp{missing}",
        "\\citeauthor{missing}",
        "\\citeyear{missing}",
        "\\parencite[p.~2]{missing}",
        "\\textcite{missing}",
        "\\autocite{missing}",
        "\\nocite{missing}",
    ],
)
def test_an_unknown_key_points_to_the_citing_line(repo, citation):
    write(repo, {BIBLIOGRAPHY: ENTRY, PAPER: f"Intro\nAs shown {citation}.\n"})

    [finding] = check(repo)
    assert (finding.path, finding.line) == (PAPER, 2)
    assert "'missing'" in finding.cause


def test_only_tex_files_are_read(repo):
    write(repo, {BIBLIOGRAPHY: ENTRY, "paper/notes.md": "\\cite{missing}\n"})

    assert check(repo) == []


@pytest.mark.parametrize(("content", "cause"), [(None, "missing"), ("@article{", "invalid")])
def test_a_missing_or_invalid_bibliography(repo, content, cause):
    write(repo, {PAPER: "\\cite{known}\n"})
    if content is not None:
        write(repo, {BIBLIOGRAPHY: content})

    [finding] = check(repo)
    assert (finding.path, finding.line) == (BIBLIOGRAPHY, 1)
    assert cause in finding.cause


@pytest.mark.parametrize(
    ("fields", "flagged"),
    [
        ("doi = {10.1000/x}", False),
        ("eprint = {2108.13264}", False),
        ("doi = { }", True),
        ("title = {No identifier}", True),
    ],
)
def test_a_cited_entry_needs_a_doi_or_eprint(repo, fields, flagged):
    library = f"{ENTRY}@misc{{other, {fields}}}\n@misc{{uncited, title = {{x}}}}\n"
    write(repo, {BIBLIOGRAPHY: library, PAPER: "\\cite{known, other}\n"})

    findings = check(repo)
    if not flagged:
        assert findings == []
    else:
        [finding] = findings
        assert (finding.path, finding.line) == (BIBLIOGRAPHY, 5)
        assert "DOI" in finding.fix


def test_commented_out_citations_are_ignored(repo):
    text = "% \\cite{gone}\nKept % old \\cite{gone}\n50\\% faster \\cite{missing}\n"
    write(repo, {BIBLIOGRAPHY: ENTRY, PAPER: text})

    [finding] = check(repo)
    assert (finding.line, "'missing'" in finding.cause) == (3, True)
