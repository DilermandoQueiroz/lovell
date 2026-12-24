import pytest
from conftest import write

from lovell import layout
from lovell.cli import main
from lovell.config import Config

OTHER_NAMES = {
    "trials/README.md": "Hypothesis: none\n",
    "manuscript/main.tex": "\\cite{missing}\n",
}


def found_lines(capsys):
    return [line for line in capsys.readouterr().out.splitlines() if line.startswith("found ")]


def test_other_folder_names_are_reported_and_nothing_is_scaffolded_beside_them(repo, capsys):
    write(repo, OTHER_NAMES)

    assert main(["init", "--research"]) == 0

    assert found_lines(capsys) == [
        'found trials → set experiments = "trials" in lovell.toml,'
        " or create experiments if it is something else",
        'found manuscript → set paper = "manuscript" in lovell.toml,'
        " or create paper if it is something else",
    ]
    assert not (repo / "experiments").exists()
    assert not (repo / "paper").exists()


def test_a_second_run_with_the_paths_set_fills_only_what_is_missing(repo, capsys):
    policy = (
        "prereg = true\nclaims = true\ncitations = true\n"
        'experiments = "trials"\npaper = "manuscript"\n'
    )
    write(repo, {**OTHER_NAMES, "manuscript/library.bib": "", "lovell.toml": policy})

    main(["init", "--research"])

    assert found_lines(capsys) == [
        'found manuscript/library.bib → set bibliography = "manuscript/library.bib" in lovell.toml,'
        " or create manuscript/references.bib if it is something else"
    ]
    assert sorted(path.name for path in (repo / "manuscript").iterdir()) == [
        "claims.toml",
        "library.bib",
        "main.tex",
    ]
    assert (repo / "trials/README.md").read_text(encoding="utf-8") == "Hypothesis: none\n"
    assert "`trials/<name>/README.md`" in (repo / "AGENTS.md").read_text(encoding="utf-8")


def test_creating_the_default_folder_answers_that_the_found_one_is_something_else(repo, capsys):
    write(repo, OTHER_NAMES)
    (repo / "paper").mkdir()
    (repo / "experiments").mkdir()

    main(["init", "--research"])

    assert found_lines(capsys) == []
    assert (repo / "paper/main.tex").exists() and (repo / "experiments/README.md").exists()


def test_a_second_run_does_not_ask_for_gates_that_are_on(repo, capsys):
    main(["init", "--research"])
    capsys.readouterr()

    main(["init", "--research"])

    assert "lovell.toml exists, left unchanged\n" in capsys.readouterr().out


def test_an_existing_paper_gets_no_second_main_tex(repo, capsys):
    write(repo, {"paper/thesis.tex": "Text.\n"})

    main(["init", "--research"])

    assert not (repo / "paper/main.tex").exists()
    assert (repo / "paper/references.bib").exists()


@pytest.mark.parametrize(
    ("files", "found"),
    [
        ({"src/app.py": "x = 1\n", "docs/index.md": "Docs.\n"}, {}),
        (
            {"work/e1/README.md": "## Hypothesis and prediction\n\nFaster.\n"},
            {"experiments": ["work"]},
        ),
        ({"src/pkg/README.md": "## Usage\n"}, {}),
        ({"main.tex": "Text.\n"}, {"paper": ["."]}),
        ({"tex/a.tex": "A\n", "tex/sections/b.tex": "B\n"}, {"paper": ["tex"]}),
        ({"a/a.tex": "A\n", "b/b.tex": "B\n"}, {"paper": ["a", "b"]}),
        (
            {"manuscript/main.tex": "Text.\n", "manuscript/figs/a.pdf": "x", "refs.bib": ""},
            {
                "paper": ["manuscript"],
                "bibliography": ["refs.bib"],
                "figures_dir": ["manuscript/figs"],
            },
        ),
        (
            {"text/m.tex": "T\n", "text/figures/a.pdf": "x", "text/references.bib": ""},
            {"paper": ["text"]},
        ),
        ({".gitignore": "build/\n", "build/out.tex": "Text.\n"}, {}),
    ],
)
def test_what_is_found(repo, files, found):
    write(repo, files)

    assert layout.find(repo, Config()) == found


WRAPPED = {
    "conf/main.tex": "\\documentclass{article}\n\\title{A\nB}\n\\begin{document}\n"
    "\\maketitle\n\\input{../text/body}\n\\bibliography{../text/mine}\n\\end{document}\n",
    "conf/template.bib": "",
    "text/body.tex": "Caching is known \\cite{known}.\n",
    "text/mine.bib": "",
}


def test_the_loaded_bib_and_the_folder_of_the_prose_are_suggested(repo, capsys):
    write(repo, WRAPPED)

    main(["init", "--research"])

    assert found_lines(capsys) == [
        'found text → set paper = "text" in lovell.toml, or create paper if it is something else',
        'found text/mine.bib → set bibliography = "text/mine.bib" in lovell.toml,'
        " or create paper/references.bib if it is something else",
    ]


def test_candidates_that_nothing_separates_are_listed_without_a_pick(repo, capsys):
    write(repo, {"a/a.tex": "A\n", "b/b.tex": "B\n", "x.bib": "", "y.bib": "", "trials/a.md": ""})
    write(repo, {"studies/a.md": ""})

    main(["init", "--research"])

    assert found_lines(capsys) == [
        "found studies, trials → set experiments to the right one in lovell.toml,"
        " or create experiments if none is",
        "found a, b → set paper to the right one in lovell.toml, or create paper if none is",
        "found x.bib, y.bib → set bibliography to the right one in lovell.toml,"
        " or create paper/references.bib if none is",
    ]


@pytest.mark.parametrize(
    ("source", "text", "libraries"),
    [
        ("tex/main.tex", "\\addbibresource[location=local]{../b/two.bib}", ["b/two.bib"]),
        ("tex/main.tex", "\\bibliography{../a/one, ../b/two}", ["a/one.bib", "b/two.bib"]),
        ("tex/main.tex", "% \\bibliography{../a/one}\n\\bibliography{../b/two}", ["b/two.bib"]),
        ("tex/main.tex", "\\bibliography{b/two}", ["b/two.bib"]),
        ("tex/main.tex", "\\bibliography{gone}", ["a/one.bib", "b/two.bib"]),
        ("tex/main.tex", "\\bibliographystyle{../a/one}", ["a/one.bib", "b/two.bib"]),
    ],
)
def test_a_bib_that_a_tex_file_loads_comes_before_the_others(repo, source, text, libraries):
    write(repo, {source: text, "a/one.bib": "", "b/two.bib": ""})

    assert layout.find(repo, Config())["bibliography"] == libraries


def test_a_chapter_loads_its_bib_from_the_folder_of_the_main_file(repo):
    write(repo, {"conf/main.tex": "\\input{../text/body}", "text/body.tex": "\\bibliography{mine}"})
    write(repo, {"conf/mine.bib": "", "other/spare.bib": ""})

    assert layout.find(repo, Config())["bibliography"] == ["conf/mine.bib"]


@pytest.mark.parametrize(
    ("conf", "text", "papers"),
    [
        ("Abstract.", "Prose \\cite{a}.", ["text"]),
        ("\\nocite{*}", "Prose.", ["text"]),
        ("% Prose \\cite{a}.", "Prose.", ["text"]),
        ("Prose \\cite{a}.", "Prose \\cite{a}.", ["conf", "text"]),
        ("\\maketitle", "\\newcommand{\\x}{y}", ["conf", "text"]),
    ],
)
def test_the_paper_is_the_folder_with_the_cited_prose(repo, conf, text, papers):
    write(repo, {"conf/main.tex": conf, "text/body.tex": text})

    assert layout.find(repo, Config())["paper"] == papers


SCAFFOLD = {
    "prereg": {"experiments/README.md"},
    "claims": {"paper/claims.toml", "paper/main.tex"},
    "citations": {"paper/main.tex", "paper/references.bib"},
    "figures": {"paper/main.tex"},
    "terms": {"paper/main.tex"},
}


@pytest.mark.parametrize("gates", [[], *([gate] for gate in SCAFFOLD), list(SCAFFOLD)])
def test_only_the_files_the_gates_read_are_scaffolded(repo, capsys, gates):
    write(repo, {"lovell.toml": "".join(f"{gate} = true\n" for gate in gates)})

    main(["init", "--research"])

    written = {
        path.relative_to(repo).as_posix()
        for folder in ("experiments", "paper")
        for path in (repo / folder).rglob("*")
    }
    assert written == set().union(*(SCAFFOLD[gate] for gate in gates))
    if "paper/main.tex" in written:
        paper = (repo / "paper/main.tex").read_text(encoding="utf-8")
        assert ("claim" in paper) == ("claims" in gates)
        assert ("references" in paper) == ("citations" in gates)
        assert ("natbib" in paper) == ("citations" in gates)
        assert "\\maketitle\n" in paper
    assert main(["check"]) == 0


def test_the_example_scaffolds_nothing_beside_its_own_files(repo, capsys):
    policy = 'citations = true\npaper = "text"\nbibliography = "text/mine.bib"\n'
    write(repo, {**WRAPPED, "lovell.toml": policy})

    main(["init", "--research"])

    assert found_lines(capsys) == []
    assert sorted(path.name for path in (repo / "text").iterdir()) == ["body.tex", "mine.bib"]
    assert not (repo / "experiments").exists() and not (repo / "paper").exists()


def test_the_scaffold_follows_the_configured_layout(repo, capsys):
    policy = (
        "prereg = true\nclaims = true\ncitations = true\n"
        'experiments = "studies"\nprediction = ["Hypothesis"]\nruns = "records"\n'
        'paper = "text"\nbibliography = "library.bib"\n'
    )
    write(repo, {"lovell.toml": policy})

    main(["init", "--research"])

    assert "a\n`## Hypothesis` section." in (repo / "studies/README.md").read_text("utf-8")
    assert "clean runs from records/ with" in (repo / "text/claims.toml").read_text("utf-8")
    assert "\\bibliography{../library}" in (repo / "text/main.tex").read_text("utf-8")
    assert (repo / "library.bib").exists()
    assert not (repo / "paper").exists() and not (repo / "experiments").exists()


def test_the_default_experiments_readme_names_both_sections(repo, capsys):
    main(["init", "--research"])

    readme = (repo / "experiments/README.md").read_text(encoding="utf-8")
    assert "`## Prediction` and a `## Refuted if` section" in readme
