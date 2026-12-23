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
    policy = 'prereg = true\nexperiments = "trials"\npaper = "manuscript"\n'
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


def test_the_scaffold_follows_the_configured_layout(repo, capsys):
    policy = (
        'claims = true\nexperiments = "studies"\nprediction = ["Hypothesis"]\nruns = "records"\n'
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
