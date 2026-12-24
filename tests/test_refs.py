import json
import urllib.error

import pytest
from conftest import write

from lovell import refs
from lovell.cli import main

BIBLIOGRAPHY = "paper/references.bib"
PAPER = "paper/main.tex"
DOI_URL = "https://api.crossref.org/works/10.1609/aaai.v32i1.11694"
DATACITE_URL = "https://api.datacite.org/dois/10.1609/aaai.v32i1.11694"
ARXIV_DOI = "10.48550/arXiv.1706.03762"
ARXIV_DOI_URL = f"https://api.datacite.org/dois/{ARXIV_DOI}"
ARXIV_URL = "https://export.arxiv.org/api/query?id_list=2108.13264v2"
LIBRARY = """@article{henderson2018,
  title = {Deep {Reinforcement} Learning that \\emph{Matters}},
  doi = {10.1609/aaai.v32i1.11694},
  year = 2018,
}
@misc{agarwal2021,
  title = {Deep Reinforcement Learning at the Edge of the Statistical Precipice},
  eprint = {2108.13264v2},
  year = {2021},
}
@misc{unsourced, title = {No identifier}}
@misc{uncited, doi = {10.1000/uncited}}
"""


def work(title, year):
    return json.dumps({"message": {"title": [title], "issued": {"date-parts": [[year, 2]]}}})


def datacite_work(title, year):
    attributes = {"titles": [{"title": title}], "publicationYear": year}
    return json.dumps({"data": {"attributes": attributes}})


def feed(*entries):
    body = "".join(
        f"<entry><id>{id}</id><title>{title}</title><published>{published}</published></entry>"
        for id, title, published in entries
    )
    return f'<feed xmlns="http://www.w3.org/2005/Atom">{body}</feed>'


ANSWERS = {
    DOI_URL: work("Deep Reinforcement Learning That Matters", 2018),
    DATACITE_URL: None,
    ARXIV_URL: feed(
        (
            "http://arxiv.org/abs/2108.13264v2",
            "Deep Reinforcement Learning at the Edge of the\n  Statistical Precipice",
            "2021-08-30T17:58:07Z",
        )
    ),
}


@pytest.fixture
def answers(monkeypatch):
    requested = []
    served = dict(ANSWERS)

    def fake(url):
        requested.append(url)
        answer = served[url]
        return None if answer is None else answer.encode()

    monkeypatch.setattr(refs, "fetch", fake)
    return served, requested


def paper(repo, library=LIBRARY):
    write(repo, {BIBLIOGRAPHY: library, PAPER: "\\citep{henderson2018,agarwal2021,unsourced}\n"})


def test_matching_references_pass_and_only_cited_identifiers_are_fetched(repo, capsys, answers):
    paper(repo)

    assert main(["refs"]) == 0
    assert capsys.readouterr().out == "lovell refs: ok\n"
    assert answers[1] == [DOI_URL, ARXIV_URL]


def test_a_repository_without_citations_passes_offline(repo, capsys, answers):
    assert main(["refs"]) == 0
    assert answers[1] == []


@pytest.mark.parametrize(
    ("url", "answer", "line"),
    [
        (
            DOI_URL,
            None,
            "paper/references.bib:1 refs: Crossref has no record of '10.1609/aaai.v32i1.11694'"
            " → correct the doi of 'henderson2018'",
        ),
        (
            DOI_URL,
            work("Deep Learning", 2018),
            "paper/references.bib:1 refs: Crossref title is 'Deep Learning'"
            " → correct the title or the doi of 'henderson2018'",
        ),
        (
            DOI_URL,
            work("Deep reinforcement learning that matters!", 2017),
            "paper/references.bib:1 refs: Crossref year is 2017"
            " → correct the year or the doi of 'henderson2018'",
        ),
        (
            ARXIV_URL,
            feed(),
            "paper/references.bib:6 refs: arXiv has no record of '2108.13264v2'"
            " → correct the eprint of 'agarwal2021'",
        ),
        (
            ARXIV_URL,
            feed(("http://arxiv.org/api/errors#incorrect_id_format", "Error", "")),
            "paper/references.bib:6 refs: arXiv has no record of '2108.13264v2'"
            " → correct the eprint of 'agarwal2021'",
        ),
        (
            ARXIV_URL,
            feed(("http://arxiv.org/abs/2108.13264v2", "Another\n  Paper", "2020-01-01")),
            "paper/references.bib:6 refs: arXiv title is 'Another Paper'"
            " → correct the title or the eprint of 'agarwal2021'",
        ),
    ],
)
def test_a_disagreeing_source_is_a_finding_on_the_entry_line(
    repo, capsys, answers, url, answer, line
):
    answers[0][url] = answer
    paper(repo)

    assert main(["refs"]) == 1
    assert capsys.readouterr().out.splitlines()[0] == line


def test_accents_written_in_latex_match_and_a_missing_year_is_not_compared(repo, capsys, answers):
    answers[0][DOI_URL] = work("Gödel’s theorem, revisited", 1999)
    library = "@article{henderson2018, title = {G{\\\"o}del's {T}heorem: Revisited}, doi = {%s}}"
    paper(repo, library % DOI_URL.rsplit("works/")[1])

    assert main(["refs"]) == 0


def test_findings_as_json(repo, capsys, answers):
    answers[0][DOI_URL] = None
    paper(repo)

    assert main(["refs", "--json"]) == 1
    [finding] = json.loads(capsys.readouterr().out)["findings"]
    assert (finding["gate"], finding["path"], finding["line"]) == ("refs", BIBLIOGRAPHY, 1)


def test_an_unreadable_bibliography_exits_two(repo, capsys, answers):
    paper(repo, "@article{")

    assert main(["refs"]) == 2
    assert f"cannot read {BIBLIOGRAPHY}" in capsys.readouterr().err


def unreachable(request, timeout):
    raise urllib.error.URLError(TimeoutError("timed out"))


def test_a_network_failure_exits_two_and_is_not_a_finding(repo, capsys, monkeypatch):
    monkeypatch.setattr(refs.urllib.request, "urlopen", unreachable)
    paper(repo)

    assert main(["refs", "--json"]) == 2
    result = json.loads(capsys.readouterr().out)
    assert result["findings"] == []
    assert result["error"] == f"could not reach {DOI_URL} (timed out)"


@pytest.mark.parametrize(("code", "expected"), [(404, None), (503, "answered HTTP 503")])
def test_fetch_maps_http_errors(monkeypatch, code, expected):
    seen = []

    def failing(request, timeout):
        seen.append((request.get_header("User-agent"), timeout))
        raise urllib.error.HTTPError(request.full_url, code, "error", {}, None)

    monkeypatch.setattr(refs.urllib.request, "urlopen", failing)

    if expected is None:
        assert refs.fetch(DOI_URL) is None
    else:
        with pytest.raises(refs.RefsError, match=expected):
            refs.fetch(DOI_URL)
    assert seen == [(refs.USER_AGENT, 10)]


@pytest.mark.parametrize(
    "written",
    ["https://doi.org/10.1609/aaai.v32i1.11694", "http://dx.doi.org/10.1609/aaai.v32i1.11694"],
)
def test_a_doi_written_as_a_link_is_looked_up_by_its_doi(repo, capsys, answers, written):
    paper(repo, LIBRARY.replace("doi = {10.1609/aaai.v32i1.11694}", f"doi = {{{written}}}"))

    assert main(["refs"]) == 0
    assert answers[1][0] == DOI_URL


def test_markup_in_a_crossref_title_is_ignored(repo, capsys, answers):
    answers[0][DOI_URL] = work("Deep Reinforcement Learning That <i>Matters</i>", 2018)
    paper(repo)

    assert main(["refs"]) == 0


def arxiv_doi_paper(repo, title="Attention is all you need", doi=ARXIV_DOI):
    entry = f"@misc{{vaswani2017, title = {{{title}}}, doi = {{{doi}}}, year = 2017}}"
    write(repo, {BIBLIOGRAPHY: entry, PAPER: "\\cite{vaswani2017}\n"})


def test_an_arxiv_doi_is_looked_up_in_datacite_only(repo, capsys, answers):
    answers[0][ARXIV_DOI_URL] = datacite_work("Attention Is All You Need", 2017)
    arxiv_doi_paper(repo)

    assert main(["refs"]) == 0
    assert answers[1] == [ARXIV_DOI_URL]


@pytest.mark.parametrize(
    ("answer", "line"),
    [
        (
            None,
            f"DataCite has no record of '{ARXIV_DOI}' → correct the doi of 'vaswani2017'",
        ),
        (
            datacite_work("Another Paper", 2017),
            "DataCite title is 'Another Paper' → correct the title or the doi of 'vaswani2017'",
        ),
        (
            datacite_work("Attention Is All You Need", 2016),
            "DataCite year is 2016 → correct the year or the doi of 'vaswani2017'",
        ),
    ],
)
def test_a_wrong_arxiv_doi_is_a_finding_that_names_datacite(repo, capsys, answers, answer, line):
    answers[0][ARXIV_DOI_URL] = answer
    arxiv_doi_paper(repo)

    assert main(["refs"]) == 1
    assert capsys.readouterr().out == f"{BIBLIOGRAPHY}:1 refs: {line}\n"


def test_a_doi_crossref_does_not_have_is_looked_up_in_datacite(repo, capsys, answers):
    answers[0][DOI_URL] = None
    answers[0][DATACITE_URL] = datacite_work("Deep Reinforcement Learning That Matters", 2018)
    paper(repo)

    assert main(["refs"]) == 0
    assert answers[1] == [DOI_URL, DATACITE_URL, ARXIV_URL]


def test_a_doi_in_neither_registry_says_that_both_were_asked(repo, capsys, answers):
    answers[0][DOI_URL] = None
    paper(repo)

    assert main(["refs"]) == 1
    first, second = capsys.readouterr().out.splitlines()
    assert "Crossref has no record of '10.1609/aaai.v32i1.11694'" in first
    assert second == "  DataCite has no record of it either"


@pytest.mark.parametrize(
    ("title", "written"),
    [("Current R&amp;D status", "Current {R\\&D} status"), ("Cut&copy", "Cut\\&copy")],
)
def test_only_html_entities_in_a_datacite_title_are_decoded(repo, capsys, answers, title, written):
    answers[0][ARXIV_DOI_URL] = datacite_work(title, 2017)
    arxiv_doi_paper(repo, title=written)

    assert main(["refs"]) == 0


@pytest.mark.parametrize(
    "answer",
    ["not json", "{}", '{"data": null}', datacite_work(5, 2017), datacite_work(["a"], 2017)],
)
def test_an_unreadable_datacite_answer_exits_two(repo, capsys, answers, answer):
    answers[0][ARXIV_DOI_URL] = answer
    arxiv_doi_paper(repo)

    assert main(["refs"]) == 2
    assert f"DataCite gave an unreadable answer for '{ARXIV_DOI}'" in capsys.readouterr().err
