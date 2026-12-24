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


def test_a_pure_rename_keeps_both_paths(repo):
    git(repo, "mv", "app.py", "moved.py")

    change = by_path(read(repo))["moved.py"]

    assert (change.old_path, change.added, change.removed) == ("app.py", (), 0)


def test_a_rename_with_edits_keeps_both_paths_and_the_edit(repo):
    git(repo, "mv", "app.py", "moved.py")
    write(repo, {"moved.py": "a = 1\nb = 2\nc = 30\n"})

    change = by_path(read(repo))["moved.py"]

    assert (change.old_path, change.added, change.removed) == ("app.py", ((3, "c = 30"),), 1)


def test_a_mode_change_is_a_change(repo):
    (repo / "app.py").chmod(0o755)

    assert "app.py" in by_path(read(repo))


def test_a_file_that_becomes_a_link_is_one_change(repo):
    (repo / "app.py").unlink()
    (repo / "app.py").symlink_to("other.py")
    write(repo, {"later.py": "x = 1\n"})
    git(repo, "add", "later.py")

    files = by_path(read(repo))

    assert (files["app.py"].added, files["app.py"].removed) == (((1, "other.py"),), 3)
    assert files["later.py"].added == ((1, "x = 1"),)


def test_a_link_that_becomes_a_file_is_one_change(repo):
    (repo / "link.py").symlink_to("app.py")
    git(repo, "add", "link.py")
    git(repo, "commit", "--quiet", "--message", "link")
    git(repo, "branch", "--force", "main")
    (repo / "link.py").unlink()
    write(repo, {"link.py": "x = 1\ny = 2\n"})

    [change] = read(repo).files

    assert (change.added, change.removed) == (((1, "x = 1"), (2, "y = 2")), 1)


def test_a_file_that_becomes_a_submodule_is_one_change(repo):
    (repo / "app.py").unlink()
    (repo / "app.py").mkdir()
    git(repo / "app.py", "init", "--quiet")
    commit(repo / "app.py", {"inner.py": "x = 1\n"})
    git(repo, "-c", "advice.addEmbeddedRepo=false", "add", "app.py")

    [change] = read(repo).files

    assert (change.path, len(change.added), change.removed) == ("app.py", 1, 3)


def test_non_utf8_content_is_read_without_failing(repo):
    commit(repo, {"latin.txt": "a\n".encode("latin-1")})
    write(repo, {"latin.txt": "café\n".encode("latin-1")})

    assert by_path(read(repo))["latin.txt"].added == ((1, "caf�"),)


def test_paths_with_spaces_tabs_and_quotes_keep_their_exact_names(repo):
    commit(repo, {"sp ace.py": "a\n", 't\tab"q.py': "b\n"})
    git(repo, "switch", "--quiet", "--create", "edit")
    write(repo, {"sp ace.py": "a2\n"})
    (repo / 't\tab"q.py').chmod(0o755)

    files = by_path(read(repo, "work"))

    assert set(files) == {"sp ace.py", 't\tab"q.py'}
    assert files["sp ace.py"].added == ((1, "a2"),)


def test_user_diff_settings_do_not_change_what_is_read(repo):
    for key, value in [("diff.noprefix", "true"), ("diff.renames", "copies")]:
        git(repo, "config", key, value)
    write(repo, {"app.py": "a = 1\nb = 2\nc = 3\nd = 4\n", "copy.py": "a = 1\nb = 2\nc = 3\n"})
    git(repo, "add", "copy.py")

    files = by_path(read(repo))

    assert files["app.py"].added == ((4, "d = 4"),)
    assert (files["copy.py"].old_path, len(files["copy.py"].added)) == (None, 3)


def test_untracked_symlinks_are_changes_without_lines(repo):
    (repo / "folder").mkdir()
    (repo / "folder" / "inner.txt").write_text("x\n", encoding="utf-8")
    (repo / "dangling.py").symlink_to("missing.py")
    (repo / "to_dir").symlink_to("folder")

    files = by_path(read(repo))

    assert files["dangling.py"].added == ()
    assert files["to_dir"].added == ()


def test_only_line_feeds_end_lines(repo):
    text = "a = ' '\nb = '\x0c'\n# c\n"
    commit(repo, {"tracked.py": "z = 0\n"})
    write(repo, {"untracked.py": text, "tracked.py": text})

    files = by_path(read(repo, "HEAD"))

    assert files["untracked.py"].added[2] == (3, "# c")
    assert files["tracked.py"].added[2] == (3, "# c")
