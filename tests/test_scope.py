from conftest import commit, git

from lovell.config import Config
from lovell.diff import read
from lovell.gates import scope


def out_of_scope(repo, *entries):
    return [finding.path for finding in scope.run(read(repo), Config(scope=entries))]


def test_no_scope_configured_runs_nothing(repo):
    commit(repo, {"anywhere.py": "x = 1\n"})

    assert scope.run(read(repo), Config()) == []


def test_a_directory_entry_covers_everything_under_it(repo):
    commit(repo, {"src/pkg/deep/module.py": "x = 1\n", "srcfile.py": "y = 2\n"})

    assert out_of_scope(repo, "src/") == ["srcfile.py"]


def test_other_entries_match_by_pattern_or_exact_path(repo):
    commit(repo, {"README.md": "hi\n", "docs/guide.md": "hi\n", "docs/img.png": "png\n"})

    assert out_of_scope(repo, "README.md", "docs/*.md") == ["docs/img.png"]


def test_a_deleted_file_outside_the_scope_is_reported(repo):
    git(repo, "rm", "--quiet", "app.py")
    git(repo, "commit", "--quiet", "--message", "delete")

    assert out_of_scope(repo, "src/") == ["app.py"]


def test_changing_the_config_itself_is_out_of_scope_unless_listed(repo):
    commit(repo, {"lovell.toml": 'scope = ["src/", "lovell.toml"]\n'})

    assert out_of_scope(repo, "src/") == ["lovell.toml"]
    assert out_of_scope(repo, "src/", "lovell.toml") == []


def test_a_finding_names_the_file_and_how_to_fix_it(repo):
    commit(repo, {"other.py": "x = 1\n"})

    [finding] = scope.run(read(repo), Config(scope=("src/",)))

    assert (finding.gate, finding.path, finding.line) == ("scope", "other.py", None)
    assert finding.cause == "changed outside the scope"
    assert finding.fix == "revert it, or add it to scope in lovell.toml"


def test_moving_a_file_in_from_outside_the_scope_is_reported(repo):
    git(repo, "mv", "app.py", "src_app.py")

    [finding] = scope.run(read(repo), Config(scope=("src_*",)))

    assert finding.path == "app.py"
