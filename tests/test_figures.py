import json
from dataclasses import replace

import pytest
from conftest import write
from test_records import record

from lovell import diff, records
from lovell.config import Config
from lovell.gates import figures

FIGURE = "paper/figures/latency/median.pdf"
SIDECAR = "paper/figures/latency/median.sources.json"
SCRIPT = "plots/latency.py"
RUN = record(id="20261214T210501Z-000001")


def check(repo, enabled=True):
    return figures.run(diff.read(repo, "main"), Config(figures=enabled))


def sources(script=SCRIPT, runs=(RUN.id,)):
    return json.dumps({"script": script, "runs": list(runs)})


@pytest.fixture
def figure(repo):
    records.write(repo, RUN)
    write(repo, {FIGURE: b"%PDF", SCRIPT: "draw()\n", SIDECAR: sources()})
    return repo


def test_no_figures_passes(repo):
    assert check(repo) == []


def test_disabled_gate_passes(repo):
    write(repo, {FIGURE: b"%PDF"})

    assert check(repo, enabled=False) == []


@pytest.mark.parametrize("suffix", sorted(figures.SUFFIXES))
def test_figure_with_sources_passes(figure, suffix):
    write(figure, {f"paper/figures/latency/median{suffix}": b"figure"})

    assert check(figure) == []


@pytest.mark.parametrize("name", ["paper/figures/a.png", "paper/figures/deep/b.SVG"])
def test_missing_sidecar_points_to_figure(repo, name):
    write(repo, {name: b"figure"})

    [finding] = check(repo)
    assert (finding.path, finding.line) == (name, 1)
    assert "no sources sidecar" in finding.cause


def test_sidecar_without_figure(figure):
    (figure / FIGURE).unlink()

    [finding] = check(figure)
    assert finding.path == SIDECAR
    assert "no figure" in finding.cause


@pytest.mark.parametrize(
    ("content", "cause"),
    [
        ("{", "not valid JSON"),
        ("[]", "expected the fields"),
        (json.dumps({"script": SCRIPT}), "expected the fields"),
        (sources(script="/plots/latency.py"), "'script'"),
        (sources(script="../latency.py"), "'script'"),
        (sources(runs=["latest"]), "'runs'"),
        (sources(script="plots/missing.py"), "does not exist"),
        (sources(runs=[]), "no runs"),
        (sources(runs=["20261214T210501Z-00000f"]), "no such record"),
    ],
)
def test_invalid_sources_point_to_sidecar(figure, content, cause):
    write(figure, {SIDECAR: content})

    [finding] = check(figure)
    assert (finding.path, finding.line) == (SIDECAR, 1)
    assert cause in finding.cause


@pytest.mark.parametrize(
    ("overrides", "cause"), [({"clean": False}, "dirty"), ({"exit_code": 1}, "exit code 1")]
)
def test_unusable_run(figure, overrides, cause):
    (figure / records.relative_path(RUN.id)).unlink()
    records.write(figure, replace(RUN, **overrides))

    [finding] = check(figure)
    assert finding.path == SIDECAR
    assert cause in finding.cause
