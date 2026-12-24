import json
from dataclasses import replace

import pytest
from conftest import commit, git, write
from test_records import record

from lovell import records
from lovell.cli import main
from lovell.config import Config, ConfigError, load, parse
from lovell.init import BLOCK, FULL_BLOCK, render_block

RUNS = "archive/runs"
LAYOUT = f"""
experiments = "expeditions"
prediction = ["Hypothesis and prediction"]
runs = "{RUNS}"
paper = "manuscript"
bibliography = "library.bib"
"""
POLICY = f"prereg = true\nclaims = true\ncitations = true\n{LAYOUT}"
README = "expeditions/e001_cache/README.md"
PREDICTION = "# Cache\n\n## Hypothesis and prediction\n\nFaster; refuted if slower.\n"
ENTRY = "@article{known,\n  title = {Known},\n  doi = {10.1000/known},\n}\n"


def out(capsys):
    return capsys.readouterr().out


@pytest.fixture
def study(repo, capsys):
    git(repo, "switch", "--quiet", "main")
    commit(
        repo,
        {
            "lovell.toml": POLICY,
            README: PREDICTION,
            "library.bib": ENTRY,
            "manuscript/main.tex": "\\cite{known} \\claim{cache}\n",
        },
    )
    git(repo, "switch", "--quiet", "work")
    git(repo, "merge", "--quiet", "main")
    for seed in range(3):
        script = 'printf %s "{\\"speedup\\": 2}" > "$LOVELL_METRICS"'
        command = ["--experiment", "e001_cache", "--seed", str(seed), "--", "sh", "-c", script]
        assert main(["run", *command]) == 0
    runs = json.dumps([path.stem for path in (repo / RUNS).glob("*.json")])
    claim = f'[[claim]]\nid = "cache"\ntext = "2x"\nexperiment = "e001_cache"\nruns = {runs}\n'
    commit(repo, {"manuscript/claims.toml": f'{claim}metric = "speedup"\nvalue = 2\n'})
    capsys.readouterr()
    return repo


def test_a_configured_layout_passes_every_gate(study, capsys):
    assert main(["check"]) == 0
    assert out(capsys) == "lovell check: ok\n"
    assert not (study / "runs").exists()


def test_a_prediction_moved_after_its_first_run_fails(study, capsys):
    write(study, {README: PREDICTION.replace("Faster", "Slower")})

    assert main(["check"]) == 1
    assert out(capsys).startswith(f"{README}:1 prereg: prediction changed since the first run")


def test_a_missing_heading_is_named_in_the_fix(study, capsys):
    write(study, {"expeditions/e002_batch/README.md": "## Prediction\n\nFaster.\n"})

    assert main(["check"]) == 1
    assert "with nonempty ## Hypothesis and prediction section" in out(capsys)


def test_a_claim_without_its_run_and_an_unknown_key_fail(study, capsys):
    run = next((study / RUNS).glob("*.json"))
    run.unlink()
    write(study, {"manuscript/more.tex": "\\cite{missing}\n"})

    assert main(["check"]) == 1
    printed = out(capsys)
    assert f"{RUNS}/{run.name}:1 claims: {RUNS}/{run.name}: no such record" in printed
    assert "manuscript/more.tex:1 citations: key 'missing' is not in library.bib" in printed


def test_a_figure_directory_and_a_knowledge_directory_are_configurable(repo, capsys):
    run = record(clean=False)
    records.write(repo, run, "records")
    write(
        repo,
        {
            "lovell.toml": 'figures = true\nknowledge = true\nruns = "records"\n'
            'figures_dir = "plots"\nknowledge_dir = "notes"\n',
            "plots/a.pdf": b"%PDF",
            "notes/cache.md": f"---\ntype: concept\n---\n[run](../records/{run.id}.json)\n",
            "notes/result.md": "---\ntype: finding\n---\n",
        },
    )

    assert main(["check"]) == 1
    printed = out(capsys)
    assert "plots/a.pdf:1 figures: figure has no sources sidecar" in printed
    assert f"notes/cache.md:4 knowledge: run {run.id} used a dirty worktree" in printed
    assert "resource is ../records/<run id>.json" in printed


def test_a_configured_experiments_directory_without_experiments_fails(repo, capsys):
    policy = 'prereg = true\nexperiments = "trials"\n'
    write(repo, {"lovell.toml": policy, "trials/README.md": "Hypothesis: none\n"})

    assert main(["check"]) == 1
    assert out(capsys) == (
        "lovell.toml prereg: no experiment has a prediction, trials/ holds no <name>/README.md"
        " → give each experiment a directory whose README.md holds"
        " ## Prediction and ## Refuted if\n"
    )


def test_the_terms_file_sits_in_the_paper_directory(repo, capsys):
    write(
        repo,
        {
            "lovell.toml": 'terms = true\npaper = "manuscript"\n',
            "manuscript/terms.toml": '[[term]]\nname = "tie block"\navoid = ["tie group"]\n',
            "manuscript/main.tex": "A tie group.\n",
        },
    )

    assert main(["check"]) == 1
    assert "manuscript/main.tex:1 terms: 'tie group'" in out(capsys)


def test_a_configured_figure_directory_that_is_missing_fails(repo, capsys):
    policy = 'figures = true\nfigures_dir = "plots"\n'
    write(repo, {"lovell.toml": policy, "paper/main.tex": "Text.\n"})

    assert main(["check"]) == 1
    assert out(capsys) == (
        "lovell.toml figures: nothing to check, plots/ is missing or empty"
        ' → set figures_dir = "<your folder>" or figures = false\n'
    )


def test_a_change_that_sets_the_path_is_checked_on_that_path(repo, capsys):
    git(repo, "switch", "--quiet", "main")
    commit(repo, {"lovell.toml": "prereg = true\n", "trials/cache/README.md": "None.\n"})
    git(repo, "switch", "--quiet", "work")
    git(repo, "merge", "--quiet", "main")
    write(repo, {"lovell.toml": 'prereg = true\nexperiments = "trials"\n'})

    assert main(["check"]) == 1
    assert out(capsys).startswith("trials/cache/README.md:1 prereg: experiment has no readable")


def test_a_change_cannot_point_a_gate_away_from_a_folder_that_exists(study):
    write(study, {"lovell.toml": 'prereg = true\nexperiments = "elsewhere"\nprediction = ["X"]\n'})

    settings = load(study, "main")
    assert (settings.experiments, settings.prediction) == (
        "expeditions",
        ("Hypothesis and prediction",),
    )


def test_the_default_layout_follows_the_paper():
    assert Config().claims_manifest == "paper/claims.toml"
    settings = parse(b'paper = "manuscript/"\nfigures_dir = "plots"\n')
    assert (settings.paper, settings.claims_manifest, settings.bibliography) == (
        "manuscript",
        "manuscript/claims.toml",
        "manuscript/references.bib",
    )
    assert settings.figures_dir == "plots"


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ('experiments = "../other"', "'experiments' must be a path inside the repository"),
        ('paper = "/tmp/paper"', "'paper' must be a path inside the repository"),
        ('bibliography = ""', "'bibliography' must be a path inside the repository"),
        ("runs = 1", "'runs' must be a str"),
        ('runs = "."', "'runs' must not hold 'experiments'"),
        ('experiments = "data/experiments"\nruns = "data"', "'runs' must not hold 'experiments'"),
        ("prediction = []", "'prediction' must be a list of README headings"),
        ("prediction = [1]", "'prediction' must be a list of README headings"),
    ],
)
def test_an_invalid_layout_is_an_error(text, message):
    with pytest.raises(ConfigError, match=message):
        parse(text.encode())


def test_the_block_names_the_configured_paths():
    block = render_block(replace(parse(POLICY.encode()), comments=True))

    assert block.startswith(BLOCK)
    assert "`expeditions/<name>/README.md` has a `## Hypothesis and prediction` section" in block
    assert f"Its record in `{RUNS}/`" in block
    assert "`manuscript/claims.toml`" in block and "`library.bib`" in block
    assert "paper/" not in block


def test_the_default_block_is_unchanged():
    assert "has a `## Prediction` and a\n  `## Refuted if` section, committed" in FULL_BLOCK
    assert "$" not in FULL_BLOCK


def test_refs_and_review_read_the_configured_paper(study, capsys, monkeypatch):
    requested = []
    monkeypatch.setattr("lovell.refs.crossref", lambda doi: requested.append(doi))
    monkeypatch.setattr("lovell.refs.datacite", lambda doi: None)

    assert main(["refs"]) == 1
    assert out(capsys).startswith("library.bib:1 refs: Crossref has no record of '10.1000/known'")
    assert requested == ["10.1000/known"]

    git(study, "switch", "--quiet", "main")
    reviewer = "cp /dev/stdin prompt.md; echo 'lovell review: ok'"
    commit(study, {"lovell.toml": f"{POLICY}reviewer = {json.dumps(reviewer)}\n"})
    git(study, "switch", "--quiet", "work")
    git(study, "merge", "--quiet", "--no-edit", "main")
    assert main(["review"]) == 0
    assert "## manuscript/claims.toml" in (study / "prompt.md").read_text(encoding="utf-8")
