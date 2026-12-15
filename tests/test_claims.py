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
    return [record(id=f"20261214T210501Z-{seed:06x}", commit=head, seed=seed) for seed in range(3)]


def manifest(evidence):
    ids = json.dumps([run.id for run in evidence])
    return f'[[claim]]\nid = "cache"\ntext = "Faster."\nexperiment = "cache"\nruns = {ids}\n'


@pytest.mark.parametrize(
    ("overrides", "cause"),
    [
        ({}, None),
        ({"seed": 0}, "distinct"),
        ({"seed": None}, "distinct"),
        ({"clean": False}, "dirty"),
        ({"exit_code": 1}, "exit code"),
        ({"experiment": "other"}, "experiment"),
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
            MANIFEST if cause == "distinct" else records.relative_path(evidence[2].id)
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
