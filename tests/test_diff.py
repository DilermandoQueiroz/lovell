import pytest
from conftest import commit, git, write

from lovell.diff import GitError, read


def by_path(diff):
    return {change.path: change for change in diff.files}


def test_no_changes_gives_an_empty_diff(repo):
    assert read(repo).files == ()


def test_modified_lines_carry_their_new_line_numbers(repo):
    commit(repo, {"app.py": "a = 1\nb = 20\nc = 3\nd = 4\n"})

    change = by_path(read(repo))["app.py"]

    assert change.added == ((2, "b = 20"), (4, "d = 4"))
    assert change.removed == 1


def test_committed_staged_and_unstaged_changes_all_count(repo):
    commit(repo, {"one.py": "x = 1\n"})
    write(repo, {"two.py": "y = 2\n"})
    git(repo, "add", "two.py")
    write(repo, {"app.py": "a = 1\n"})

    files = by_path(read(repo))

    assert set(files) == {"one.py", "two.py", "app.py"}
    assert files["app.py"].removed == 2


def test_untracked_files_count_as_added(repo):
    write(repo, {"new/module.py": "first\nsecond\n"})

    assert by_path(read(repo))["new/module.py"].added == ((1, "first"), (2, "second"))


def test_ignored_and_binary_untracked_files_add_no_lines(repo):
    commit(repo, {".gitignore": "build/\n"})
    write(repo, {"build/out.py": "x = 1\n", "logo.png": b"\x89PNG\0\0data"})

    files = by_path(read(repo))

    assert "build/out.py" not in files
    assert files["logo.png"].added == ()


def test_deleted_files_count_removed_lines(repo):
    git(repo, "rm", "--quiet", "app.py")

    change = by_path(read(repo))["app.py"]

    assert change.added == ()
    assert change.removed == 3


def test_added_lines_that_look_like_headers_are_content(repo):
    commit(repo, {"notes.md": "++ b/x\n-- a/y\n"})

    assert by_path(read(repo))["notes.md"].added == ((1, "++ b/x"), (2, "-- a/y"))


def test_changes_on_the_base_branch_after_forking_are_ignored(repo):
    git(repo, "switch", "--quiet", "main")
    commit(repo, {"main_only.py": "m = 1\n"})
    git(repo, "switch", "--quiet", "work")

    assert "main_only.py" not in by_path(read(repo))


def test_an_explicit_base_is_used(repo):
    commit(repo, {"one.py": "x = 1\n"})
    first = git(repo, "rev-parse", "HEAD").strip()
    commit(repo, {"two.py": "y = 2\n"})

    assert set(by_path(read(repo, first))) == {"two.py"}


def test_an_unknown_base_is_an_error(repo):
    with pytest.raises(GitError, match="no merge base"):
        read(repo, "does-not-exist")
