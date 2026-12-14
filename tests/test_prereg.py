import pytest
from conftest import commit, git, write
from test_records import record

from lovell import diff, records
from lovell.config import Config
from lovell.experiments import digest
from lovell.gates import prereg

README = "experiments/cache/README.md"
PREDICTION = "## Prediction\nFaster.\n\n## Refuted if\nSlower.\n"


def check(repo):
    return prereg.run(diff.read(repo, "main"), Config(prereg=True))


def test_no_experiments_passes(repo):
    assert check(repo) == []


def test_missing_prediction_sections(repo):
    write(repo, {README: "## Prediction\nFaster.\n"})

    [finding] = check(repo)
    assert finding.path == README
    assert "Refuted if" in finding.fix


@pytest.mark.parametrize(
    ("before", "after", "record_prediction", "commit_missing", "cause"),
    [
        (PREDICTION, PREDICTION, None, False, "has no prediction"),
        (PREDICTION, PREDICTION + "Still slower.\n", digest(PREDICTION), False, "first run"),
        ("# Cache\n", PREDICTION, digest(PREDICTION), False, "at the run commit"),
        (None, PREDICTION, digest(PREDICTION), False, "at the run commit"),
        (PREDICTION, PREDICTION, digest(PREDICTION), True, "at the run commit"),
        (PREDICTION + "Still slower.\n", PREDICTION, digest(PREDICTION), False, "does not match"),
        (PREDICTION, PREDICTION, digest(PREDICTION), False, None),
    ],
)
def test_run_predictions(repo, before, after, record_prediction, commit_missing, cause):
    if before is not None:
        commit(repo, {README: before})
    run_commit = "0" * 40 if commit_missing else git(repo, "rev-parse", "HEAD").strip()
    run = record(commit=run_commit, prediction=record_prediction)
    records.write(repo, run)
    write(repo, {README: after})

    findings = check(repo)
    if cause is None:
        assert findings == []
    else:
        [finding] = findings
        assert cause in finding.cause
        assert finding.path == (README if cause == "first run" else records.relative_path(run.id))
        assert finding.line == 1


def test_malformed_record_points_to_record(repo):
    path = records.relative_path(record().id)
    write(repo, {README: PREDICTION, path: "{"})

    [finding] = check(repo)
    assert finding.path == path
    assert "not valid JSON" in finding.cause


def test_current_prediction_is_compared_to_earliest_run(repo):
    commit(repo, {README: PREDICTION})
    head = git(repo, "rev-parse", "HEAD").strip()
    later_prediction = PREDICTION + "Still slower.\n"
    commit(repo, {README: later_prediction})
    later_head = git(repo, "rev-parse", "HEAD").strip()
    records.write(
        repo,
        record(
            id="20261214T210501Z-000001",
            commit=later_head,
            prediction=digest(later_prediction),
            started="2026-12-14T22:00:00Z",
        ),
    )
    first = record(commit=head, prediction=digest(PREDICTION))
    records.write(repo, first)
    commit(repo, {README: PREDICTION})
    assert check(repo) == []

    write(repo, {README: later_prediction})
    [finding] = check(repo)
    assert first.id in finding.cause


def test_deleting_an_experiment_after_a_run_is_a_moved_prediction(repo):
    commit(repo, {README: PREDICTION})
    head = git(repo, "rev-parse", "HEAD").strip()
    records.write(repo, record(commit=head, prediction=digest(PREDICTION)))
    git(repo, "rm", "--quiet", README)

    [finding] = check(repo)
    assert finding.path == README
    assert "no readable prediction" in finding.cause
