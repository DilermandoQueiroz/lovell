import pytest

from lovell import bib

LIBRARY = """% notes outside entries are ignored
@String{venue = "NeurIPS"}
@comment{ignored {nested} text}
@preamble{"\\newcommand{\\noop}[1]{}"}

@Article{henderson2018,
  Title = {Deep {Reinforcement} Learning that {Matters}},
  DOI = "10.1609/aaai.v32i1.11694",
  year = 2018,
}
@misc{ agarwal2021 , eprint = {2108.13264}}
"""


def test_entries_are_read_by_key_with_their_line():
    entries = bib.parse(LIBRARY)

    assert list(entries) == ["henderson2018", "agarwal2021"]
    henderson = entries["henderson2018"]
    assert henderson.kind == "article"
    assert henderson.line == 6
    assert henderson.fields == {
        "title": "Deep {Reinforcement} Learning that {Matters}",
        "doi": "10.1609/aaai.v32i1.11694",
        "year": "2018",
    }
    assert entries["agarwal2021"].fields == {"eprint": "2108.13264"}
    assert entries["agarwal2021"].line == 11


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("@article{a, title = {open\n", "line 1: unterminated value"),
        ("@article{a, title {x}}", "line 1: expected '='"),
        ("@article{a title = {x}}", "line 1: expected ','"),
        ("@article a, title = {x}}", "line 1: expected '{'"),
        ("@{a, title = {x}}", "line 1: expected an entry type"),
        ("\n@article{, title = {x}}", "line 2: expected a citation key"),
        ("@article{a}\n@book{a}\n", "line 2: duplicate key 'a'"),
    ],
)
def test_malformed_input_names_the_line(text, message):
    with pytest.raises(ValueError, match=message):
        bib.parse(text)
