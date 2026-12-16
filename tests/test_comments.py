from conftest import commit, git, write

from lovell.config import Config
from lovell.diff import read
from lovell.gates import comments
from lovell.report import Finding


def test_comments_gate_is_opt_in(repo):
    write(repo, {"extra.py": "# prose\n"})
    assert comments.run(read(repo), Config()) == []


def test_reports_added_comments_and_each_kind_of_docstring(repo):
    write(
        repo,
        {
            "extra.py": (
                '"""module\ndocstring"""\n'
                "class Example:\n"
                '    "class docstring"\n'
                "    def method(self):\n"
                '        "method docstring"\n'
                "        return 1  # inline comment\n"
                "    async def other(self):\n"
                '        "async docstring"\n'
                '        text = "# inside a string"\n'
                '        "ordinary expression"\n'
            )
        },
    )

    assert comments.run(read(repo), Config(comments=True)) == [
        Finding(
            "comments",
            cause,
            "delete it; let names and structure explain the code",
            "extra.py",
            line,
        )
        for line, cause in [
            (1, "added docstring"),
            (4, "added docstring"),
            (6, "added docstring"),
            (7, "added comment"),
            (9, "added docstring"),
        ]
    ]


def test_uses_first_added_line_inside_existing_docstring(repo):
    write(repo, {"app.py": '"""existing\nold\nend"""\n# existing comment\n'})
    git(repo, "add", "app.py")
    git(repo, "commit", "--quiet", "-m", "baseline")
    write(repo, {"app.py": '"""existing\nnew\nmore\nend"""\n# existing comment\n'})

    [finding] = comments.run(read(repo, "HEAD"), Config(comments=True))

    assert (finding.cause, finding.line) == ("added docstring", 2)


def test_skips_directives_and_unusable_files(repo):
    directives = "noqa type: pragma fmt: pyright: mypy: ruff: pylint:".split()
    write(
        repo,
        {
            "encoded.py": (
                b"#!/usr/bin/env python\n# coding: latin-1\nvalue = 'caf\xe9'\n"
                + "".join(f"# {directive} explanation\n" for directive in directives).encode()
                + b"# ordinary comment\n"
            ),
            "notes.txt": "# prose\n",
            "parse_error.py": "# ignored\nreturn = 1\n",
            "token_error.py": '# ignored\nvalue = """\n',
        },
    )
    diff = read(repo)
    (repo / "parse_error.py").unlink()
    write(repo, {"syntax_error.py": "# ignored\nreturn = 1\n"})

    [finding] = comments.run(diff, Config(comments=True))
    assert (finding.path, finding.line) == ("encoded.py", 12)
    assert len(comments.run(read(repo), Config(comments=True))) == 1


def test_unchanged_inline_comments_survive_code_edits(repo):
    commit(repo, {"app.py": "x = 1  # why\n"})
    write(repo, {"app.py": "x = 2  # why\ny = 3  # new\n"})

    [finding] = comments.run(read(repo, "HEAD"), Config(comments=True))

    assert finding.line == 2


def test_comments_in_a_renamed_file_are_not_new(repo):
    commit(repo, {"old.py": "# kept\nx = 1\n"})
    git(repo, "mv", "old.py", "new.py")

    assert comments.run(read(repo, "HEAD"), Config(comments=True)) == []


def test_python_symlinks_are_not_followed(repo):
    commit(repo, {"target.txt": "# prose\n"})
    (repo / "link.py").symlink_to("target.txt")

    assert comments.run(read(repo, "HEAD"), Config(comments=True)) == []


def test_a_copy_of_an_unchanged_comment_is_still_new(repo):
    commit(repo, {"app.py": "x = 1  # why\n"})
    write(repo, {"app.py": "x = 1  # why\ny = 2  # why\n"})

    [finding] = comments.run(read(repo, "HEAD"), Config(comments=True))

    assert finding.line == 2


def test_excluded_paths_are_not_checked(repo):
    write(repo, {"vendor/lib.py": "# vendored\n", "src/app.py": "x = 1  # why\n"})

    [finding] = comments.run(read(repo), Config(comments=True, exclude=("vendor/",)))

    assert finding.path == "src/app.py"


def test_a_reworded_comment_and_a_rewrapped_docstring_are_not_new(repo):
    commit(
        repo,
        {
            "app.py": 'def f():\n    """One two three\n    four."""\n    # old words\n',
            "inline.py": "x = 1  # why\n",
        },
    )
    write(
        repo,
        {
            "app.py": 'def f():\n    """One two\n    three four."""\n    # new words\n',
            "inline.py": "x = 2  # because\n",
        },
    )

    assert comments.run(read(repo, "HEAD"), Config(comments=True)) == []


def test_a_comment_added_next_to_an_edited_one_is_new(repo):
    commit(repo, {"app.py": "# old\nx = 1\n"})
    write(repo, {"app.py": "# new\n# extra\nx = 1\n"})

    [finding] = comments.run(read(repo, "HEAD"), Config(comments=True))

    assert finding.line == 2


def test_a_short_comment_grown_into_a_paragraph_is_new(repo):
    commit(repo, {"app.py": "# sum\nx = 1\n"})
    write(repo, {"app.py": "# sum the items\n# because callers\n# pass lists\nx = 1\n"})

    findings = comments.run(read(repo, "HEAD"), Config(comments=True))

    assert [finding.line for finding in findings] == [2, 3]


def test_a_docstring_in_another_definition_is_new(repo):
    commit(repo, {"app.py": 'def f():\n    """doc"""\n\n\ndef g():\n    pass\n'})
    write(repo, {"app.py": 'def f():\n    pass\n\n\ndef g():\n    """doc"""\n'})

    [finding] = comments.run(read(repo, "HEAD"), Config(comments=True))

    assert (finding.cause, finding.line) == ("added docstring", 6)
