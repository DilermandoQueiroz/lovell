from conftest import commit

from lovell.config import Config
from lovell.diff import read
from lovell.gates import budget


def test_no_budget_configured_runs_nothing(repo):
    commit(repo, {"big.py": "x\n" * 500})

    assert budget.run(read(repo), Config()) == []


def test_added_and_removed_lines_both_count(repo):
    commit(repo, {"app.py": "a = 1\nb = 20\nc = 3\n", "new.py": "x\ny\n"})

    [finding] = budget.run(read(repo), Config(budget=3))

    assert finding.cause == "4 changed lines, budget 3"


def test_exactly_at_budget_passes(repo):
    commit(repo, {"new.py": "x\ny\nz\n"})

    assert budget.run(read(repo), Config(budget=3)) == []


def test_lockfiles_do_not_count_wherever_they_live(repo):
    commit(repo, {"uv.lock": "x\n" * 100, "web/package-lock.json": "x\n" * 100, "new.py": "x\n"})

    assert budget.run(read(repo), Config(budget=1)) == []


def test_excluded_paths_do_not_count(repo):
    commit(repo, {"vendor/lib.py": "x\n" * 100, "schema.graphql": "x\n" * 100, "new.py": "x\n"})

    assert budget.run(read(repo), Config(budget=1, exclude=("vendor/", "*.graphql"))) == []


def test_over_budget_gives_one_finding_without_a_path(repo):
    commit(repo, {"one.py": "x\n" * 5, "two.py": "y\n" * 5})

    [finding] = budget.run(read(repo), Config(budget=9))

    assert (finding.gate, finding.path, finding.line) == ("budget", None, None)
    assert finding.cause == "10 changed lines, budget 9"
    assert finding.fix.startswith("split the change, or ship the smallest valuable slice")
