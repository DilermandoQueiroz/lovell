import json
from dataclasses import replace

import pytest
from conftest import commit, git, write
from test_records import record

from lovell import diff, records
from lovell.config import Config
from lovell.gates import claims

MANIFEST = "paper/claims.toml"
PAPER = "paper/chapter/results.typ"


def check(repo, seeds=3):
    return claims.run(diff.read(repo, "main"), Config(claims=True, seeds=seeds))


def test_no_paper_passes(repo):
    assert check(repo) == []


@pytest.fixture
def evidence(repo):
    commit(repo, {PAPER: "Results\n{claim:cache}\n"})
    head = git(repo, "rev-parse", "HEAD").strip()
    return [
        record(id=f"20261214T210501Z-{seed:06x}", commit=head, seed=seed, metrics={"speedup": ms})
        for seed, ms in enumerate([0.121, 0.118, 0.125])
    ]


def manifest(evidence, measure='metric = "speedup"\nvalue = 0.12\n'):
    ids = json.dumps([run.id for run in evidence])
    claim = f'id = "cache"\ntext = "Faster."\nexperiment = "cache"\nruns = {ids}\n'
    return f"[[claim]]\n{claim}{measure}"


@pytest.mark.parametrize(
    ("overrides", "cause"),
    [
        ({}, None),
        ({"seed": 0}, "distinct"),
        ({"seed": None}, "distinct"),
        ({"clean": False}, "dirty"),
        ({"exit_code": 1}, "exit code"),
        ({"experiment": "other"}, "experiment"),
        ({"metrics": {}}, "did not record metric 'speedup'"),
        ({"metrics": {"speedup": 0.2}}, "runs average 0.1463"),
        (None, "no such record"),
    ],
)
def test_claim_evidence(repo, evidence, overrides, cause):
    for run in evidence[:2]:
        records.write(repo, run)
    if overrides is not None:
        records.write(repo, replace(evidence[2], **overrides))
    write(repo, {MANIFEST: manifest(evidence)})

    findings = check(repo)
    if cause is None:
        assert findings == []
    else:
        [finding] = [finding for finding in findings if cause in finding.cause]
        assert len(findings) == (2 if overrides is None else 1)
        assert cause in finding.cause
        assert finding.path == (
            MANIFEST
            if cause in ("distinct", "runs average 0.1463")
            else records.relative_path(evidence[2].id)
        )
        assert finding.line == 1


@pytest.mark.parametrize(("seeds", "count"), [(3, 0), (4, 1), (1, 0)])
def test_the_seed_floor_is_configurable(repo, evidence, seeds, count):
    for run in evidence:
        records.write(repo, run)
    write(repo, {MANIFEST: manifest(evidence)})

    findings = check(repo, seeds)
    assert len(findings) == count
    assert all(f"fewer than {seeds} distinct" in finding.cause for finding in findings)


@pytest.mark.parametrize("suffix", [".md", ".tex", ".typ"])
@pytest.mark.parametrize("marker", ["{claim:unknown}", "\\claim{unknown}"])
def test_unknown_claim_points_to_citation(repo, suffix, marker):
    path = f"paper/chapter/results{suffix}"
    write(repo, {MANIFEST: "claim = []\n", path: f"Results\n{marker}\n"})

    [finding] = check(repo)
    assert finding.path == path
    assert finding.line == 2
    assert "unknown" in finding.cause


@pytest.mark.parametrize("content", ["[[claim", "claim = [1]", None])
def test_invalid_manifest(repo, content):
    write(repo, {PAPER: "Results\n"})
    if content is not None:
        write(repo, {MANIFEST: content})

    [finding] = check(repo)
    assert finding.path == MANIFEST


def test_duplicate_claim_id(repo, evidence):
    write(repo, {MANIFEST: manifest(evidence) * 2})

    [finding] = check(repo)
    assert finding.path == MANIFEST
    assert "duplicate" in finding.cause


@pytest.mark.parametrize(
    ("value", "cause"),
    [
        ("0.12", None),
        ("0.1213", None),
        ("0.122", "runs average 0.1213"),
        ("0.120", "runs average 0.1213"),
        ("1.2e-1", None),
        ("0", None),
        ("1", "runs average 0.1213"),
    ],
)
def test_the_value_matches_the_mean_at_its_written_precision(repo, evidence, value, cause):
    for run in evidence:
        records.write(repo, run)
    write(repo, {MANIFEST: manifest(evidence, f'metric = "speedup"\nvalue = {value}\n')})

    findings = check(repo)
    if cause is None:
        assert findings == []
    else:
        [finding] = findings
        assert cause in finding.cause
        assert finding.path == MANIFEST


def test_a_claim_without_a_metric_is_a_finding(repo, evidence):
    for run in evidence:
        records.write(repo, run)
    write(repo, {MANIFEST: manifest(evidence, "")})

    [finding] = check(repo)
    assert finding.path == MANIFEST
    assert "names no metric" in finding.cause


@pytest.mark.parametrize(
    "measure",
    [
        'metric = "speedup"\n',
        "value = 0.12\n",
        "metric = 1\nvalue = 0.12\n",
        'metric = "speedup"\nvalue = "0.12"\n',
        'metric = "speedup"\nvalue = true\n',
        'metric = "speedup"\nvalue = nan\n',
    ],
)
def test_an_invalid_metric_or_value_is_a_manifest_error(repo, evidence, measure):
    write(repo, {MANIFEST: manifest(evidence, measure)})

    [finding] = check(repo)
    assert finding.path == MANIFEST
    assert "invalid claims manifest" in finding.cause
