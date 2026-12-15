import json

import pytest

from lovell.records import Record, RecordError, read, read_all, write


def record(**overrides) -> Record:
    values = {
        "id": "20261214T210501Z-3f2a1c",
        "experiment": "cache",
        "command": "python run.py",
        "seed": 0,
        "commit": "a" * 40,
        "clean": True,
        "prediction": "b" * 64,
        "exit_code": 0,
        "started": "2026-12-14T21:05:01Z",
        "seconds": 1.5,
    }
    return Record(**{**values, **overrides})


def test_a_written_record_reads_back(tmp_path):
    write(tmp_path, record())

    assert read(tmp_path, "20261214T210501Z-3f2a1c") == record()


def test_a_record_is_never_rewritten(tmp_path):
    write(tmp_path, record())

    with pytest.raises(FileExistsError):
        write(tmp_path, record(exit_code=1))


def test_records_come_back_in_start_order(tmp_path):
    later = record(id="20261214T220000Z-000001", started="2026-12-14T22:00:00Z")
    write(tmp_path, later)
    write(tmp_path, record())

    assert [found.id for found in read_all(tmp_path)] == [record().id, later.id]


def test_no_runs_directory_means_no_records(tmp_path):
    assert read_all(tmp_path) == []


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"seed": "0"}, "'seed' has the wrong type"),
        ({"clean": 1}, "'clean' has the wrong type"),
        ({"version": 3}, "unsupported version 3"),
        ({"metrics": []}, "'metrics' has the wrong type"),
        ({"metrics": {"loss": "0.1"}}, "metric 'loss' is not a finite number"),
        ({"metrics": {"loss": True}}, "metric 'loss' is not a finite number"),
        ({"id": "20261214T210501Z-ffffff"}, "id does not match the file name"),
    ],
)
def test_an_invalid_record_names_the_problem(tmp_path, change, message):
    path = write(tmp_path, record())
    data = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**data, **change}), encoding="utf-8")

    with pytest.raises(RecordError, match=message):
        read(tmp_path, "20261214T210501Z-3f2a1c")


def test_a_missing_field_is_reported(tmp_path):
    path = write(tmp_path, record())
    data = json.loads(path.read_text(encoding="utf-8"))
    del data["prediction"]
    path.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(RecordError, match="expected the fields"):
        read(tmp_path, "20261214T210501Z-3f2a1c")


def test_a_missing_record_is_reported(tmp_path):
    with pytest.raises(RecordError, match="no such record"):
        read(tmp_path, "20261214T210501Z-3f2a1c")


def test_a_record_keeps_its_metrics(tmp_path):
    write(tmp_path, record(metrics={"loss": 0.25, "steps": 100}))

    assert read(tmp_path, "20261214T210501Z-3f2a1c").metrics == {"loss": 0.25, "steps": 100}


def test_a_version_1_record_reads_with_no_metrics(tmp_path):
    path = write(tmp_path, record())
    data = json.loads(path.read_text(encoding="utf-8"))
    del data["metrics"]
    path.write_text(json.dumps({**data, "version": 1}), encoding="utf-8")

    found = read(tmp_path, "20261214T210501Z-3f2a1c")
    assert found.metrics == {}
    assert found.version == 1


def test_a_version_1_record_with_metrics_is_rejected(tmp_path):
    path = write(tmp_path, record())
    data = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**data, "version": 1}), encoding="utf-8")

    with pytest.raises(RecordError, match="expected the fields"):
        read(tmp_path, "20261214T210501Z-3f2a1c")
