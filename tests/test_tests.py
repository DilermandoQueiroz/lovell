from conftest import commit, git

from lovell.config import Config
from lovell.diff import read
from lovell.gates import tests
from lovell.report import Finding

TOTAL = "def total(items):\n    return sum(items)\n"
TEST_TOTAL = "from app import total\n\n\ndef test_total():\n    assert total([1, 2]) == 3\n"
ON = Config(tests=True)


def deleted(repo):
    return [(finding.path, finding.line, finding.cause) for finding in tests.run(read(repo), ON)]


def on_main(repo, files):
    git(repo, "switch", "--quiet", "main")
    commit(repo, files)
    git(repo, "switch", "--quiet", "work")
    git(repo, "merge", "--quiet", "main")


def test_tests_gate_is_opt_in(repo):
    on_main(repo, {"app.py": TOTAL, "tests/test_app.py": TEST_TOTAL})
    git(repo, "rm", "--quiet", "tests/test_app.py")

    assert tests.run(read(repo), Config()) == []


def test_a_deleted_test_function_is_reported_with_its_base_line(repo):
    on_main(repo, {"app.py": TOTAL, "tests/test_app.py": TEST_TOTAL})
    git(repo, "rm", "--quiet", "tests/test_app.py")

    assert tests.run(read(repo), ON) == [
        Finding(
            "tests",
            "deleted test 'test_total'",
            "restore it, or delete the code it tests in the same change",
            "tests/test_app.py",
            4,
        )
    ]


def test_a_test_function_removed_from_a_kept_file_is_reported(repo):
    extra = "\n\ndef test_empty():\n    pass\n"
    on_main(repo, {"app.py": TOTAL, "test_app.py": TEST_TOTAL + extra})
    commit(repo, {"test_app.py": TEST_TOTAL})

    assert deleted(repo) == [("test_app.py", 8, "deleted test 'test_empty'")]


def test_a_deleted_test_file_without_test_functions_is_reported(repo):
    on_main(repo, {"tests/fixtures.json": "{}\n"})
    git(repo, "rm", "--quiet", "tests/fixtures.json")

    assert deleted(repo) == [("tests/fixtures.json", None, "deleted test file")]


def test_files_outside_tests_are_not_test_files(repo):
    on_main(repo, {"helpers.py": "def test_like():\n    pass\n", "app_test.py": "x = 1\n"})
    git(repo, "rm", "--quiet", "helpers.py", "app_test.py")

    assert deleted(repo) == [("app_test.py", None, "deleted test file")]


def test_a_renamed_test_file_is_not_reported(repo):
    on_main(repo, {"app.py": TOTAL, "tests/test_app.py": TEST_TOTAL})
    git(repo, "mv", "tests/test_app.py", "tests/test_total.py")

    assert deleted(repo) == []


def test_a_test_function_moved_to_another_test_file_is_not_reported(repo):
    on_main(repo, {"app.py": TOTAL, "tests/test_app.py": TEST_TOTAL})
    git(repo, "rm", "--quiet", "tests/test_app.py")
    commit(repo, {"tests/test_sums.py": "import app\n\n\ndef test_total():\n    assert app\n"})

    assert deleted(repo) == []


def test_a_test_deleted_with_the_module_it_imports_is_not_reported(repo):
    on_main(repo, {"pkg/app.py": TOTAL, "tests/test_app.py": TEST_TOTAL.replace("app", "pkg.app")})
    git(repo, "rm", "--quiet", "pkg/app.py", "tests/test_app.py")

    assert deleted(repo) == []


def test_a_from_import_of_a_deleted_module_counts(repo):
    test = "from pkg import app\n\n\ndef test_total():\n    assert app.total([1]) == 1\n"
    on_main(repo, {"src/pkg/app.py": TOTAL, "tests/test_app.py": test})
    git(repo, "rm", "--quiet", "src/pkg/app.py", "tests/test_app.py")

    assert deleted(repo) == []


def test_deleting_an_unrelated_module_does_not_excuse_a_deleted_test(repo):
    on_main(repo, {"app.py": TOTAL, "other.py": "x = 1\n", "tests/test_app.py": TEST_TOTAL})
    git(repo, "rm", "--quiet", "other.py", "tests/test_app.py")

    assert deleted(repo) == [("tests/test_app.py", 4, "deleted test 'test_total'")]
