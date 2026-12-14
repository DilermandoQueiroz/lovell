from lovell.config import Config
from lovell.diff import read
from lovell.gates import checks


def test_no_check_configured_runs_nothing(repo):
    assert checks.run(read(repo), Config()) == []


def test_a_passing_check_has_no_findings(repo):
    assert checks.run(read(repo), Config(check="true")) == []


def test_a_failing_check_reports_its_exit_code_and_output_tail(repo):
    command = "for i in $(seq 1 40); do echo line$i; done; exit 3"

    [finding] = checks.run(read(repo), Config(check=command))

    assert finding.gate == "checks"
    assert "exited 3" in finding.cause
    assert finding.detail.splitlines() == [f"line{i}" for i in range(11, 41)]


def test_the_check_runs_from_the_repository_root(repo, monkeypatch):
    (repo / "sub").mkdir()
    monkeypatch.chdir(repo / "sub")

    assert checks.run(read(repo), Config(check="test -f app.py")) == []
