import json
import shlex

import pytest
from conftest import commit, git, write

from lovell.cli import main


def configure(repo, reviewer, *extra):
    lines = [f"reviewer = {json.dumps(reviewer)}", *extra]
    write(repo, {"lovell.toml": "\n".join(lines) + "\n"})


def answering(text):
    return f"cat > /dev/null; printf %s {shlex.quote(text)}"


def test_findings_are_parsed_and_exit_one(repo, capsys):
    configure(
        repo,
        answering(
            "app.py:2 review: b is off by one → use 3\n"
            "  the caller expects 3\n"
            "review: the test proves nothing → assert the value\n"
        ),
    )

    assert main(["review"]) == 1
    assert capsys.readouterr().out.splitlines() == [
        "app.py:2 review: b is off by one → use 3",
        "  the caller expects 3",
        "review: the test proves nothing → assert the value",
    ]


def test_findings_as_json(repo, capsys):
    configure(repo, answering("app.py review: wrong → right\n"))

    assert main(["review", "--json"]) == 1
    [finding] = json.loads(capsys.readouterr().out)["findings"]
    assert finding == {
        "gate": "review",
        "cause": "wrong",
        "fix": "right",
        "path": "app.py",
        "line": None,
        "detail": "",
    }


def test_no_findings_prints_ok_and_exits_zero(repo, capsys):
    configure(repo, answering("\nlovell review: ok\n"))

    assert main(["review"]) == 0
    assert capsys.readouterr().out == "lovell review: ok\n"


def test_malformed_output_exits_two_with_the_tail(repo, capsys):
    configure(repo, "cat > /dev/null; for i in $(seq 1 40); do echo line$i; done")

    assert main(["review"]) == 2
    err = capsys.readouterr().err
    assert "not in lovell's finding format" in err
    assert "line11\n" in err
    assert "line10\n" not in err


def test_an_empty_answer_exits_two(repo, capsys):
    configure(repo, "cat > /dev/null")

    assert main(["review"]) == 2
    assert "empty answer" in capsys.readouterr().err


def test_a_failing_reviewer_exits_two_with_its_output(repo, capsys):
    configure(repo, "cat > /dev/null; echo rate limited >&2; exit 3")

    assert main(["review", "--json"]) == 2
    error = json.loads(capsys.readouterr().out)["error"]
    assert "exited 3" in error
    assert "rate limited" in error


def test_an_oversized_diff_is_refused_before_the_reviewer_runs(repo, capsys, tmp_path_factory):
    marker = tmp_path_factory.mktemp("marker") / "ran"
    configure(repo, f"touch {marker}", "review_max_lines = 3")
    write(repo, {"big.py": "x = 1\n" * 5})

    assert main(["review"]) == 2
    assert "review_max_lines = 3" in capsys.readouterr().err
    assert not marker.exists()


def test_a_missing_reviewer_is_refused(repo, capsys):
    assert main(["review"]) == 2
    assert "no reviewer set" in capsys.readouterr().err


def test_the_prompt_holds_the_diff_and_claims(repo, capsys, tmp_path_factory):
    prompt = tmp_path_factory.mktemp("prompt") / "prompt.txt"
    commit(repo, {"app.py": "a = 1\nb = 20\nc = 3\n"})
    write(repo, {"paper/claims.toml": '[[claim]]\nid = "speedup"\n', "new.py": "fresh = 1\n"})
    configure(repo, f"cat > {prompt}; echo 'lovell review: ok'")

    assert main(["review"]) == 0
    text = prompt.read_text(encoding="utf-8")
    assert "lovell review: ok" in text
    assert "-b = 2\n+b = 20\n" in text
    assert "+fresh = 1\n" in text
    assert 'id = "speedup"' in text


def test_the_reviewer_runs_from_the_repository_root(repo, capsys, monkeypatch):
    configure(repo, "cat > /dev/null; test -f app.py && echo 'lovell review: ok'")
    (repo / "sub").mkdir()
    monkeypatch.chdir(repo / "sub")

    assert main(["review"]) == 0


@pytest.fixture
def outside(tmp_path_factory):
    directory = tmp_path_factory.mktemp("outside")
    for name in ("claims.toml", "null"):
        (directory / name).write_text("dummy text outside\n", encoding="utf-8")
    return directory


@pytest.fixture
def prompt(repo, tmp_path_factory):
    path = tmp_path_factory.mktemp("prompt") / "prompt.txt"
    configure(repo, f"cat > {path}; echo 'lovell review: ok'")
    return path


@pytest.mark.parametrize("link", ["paper/claims.toml", "paper"])
def test_a_manifest_that_leads_outside_stops_before_the_reviewer(
    repo, capsys, prompt, outside, link
):
    path = repo / link
    path.parent.mkdir(exist_ok=True)
    path.symlink_to(outside / "claims.toml" if path.suffix else outside)
    git(repo, "add", "--all")
    git(repo, "commit", "--quiet", "--message", "link")

    assert main(["review"]) == 2
    err = capsys.readouterr().err
    assert "paper/claims.toml leads outside the repository" in err
    assert "dummy text" not in err
    assert not prompt.exists()


def test_replacing_an_outside_link_with_a_regular_manifest_is_reviewed(repo, prompt, outside):
    (repo / "paper").mkdir()
    (repo / "paper/claims.toml").symlink_to(outside / "claims.toml")
    git(repo, "add", "--all")
    git(repo, "commit", "--quiet", "--message", "link")
    git(repo, "branch", "--force", "main")
    (repo / "paper/claims.toml").unlink()
    write(repo, {"paper/claims.toml": "[[claim]]\n", "new.py": "n = 1\n"})

    assert main(["review"]) == 0
    text = prompt.read_text(encoding="utf-8")
    assert "## paper/claims.toml\n\n[[claim]]\n" in text
    assert "dummy text" not in text


def test_replacing_a_regular_manifest_with_an_outside_link_stops(repo, capsys, prompt, outside):
    commit(repo, {"paper/claims.toml": "[[claim]]\n"})
    git(repo, "branch", "--force", "main")
    (repo / "paper/claims.toml").unlink()
    (repo / "paper/claims.toml").symlink_to(outside / "claims.toml")

    assert main(["review"]) == 2
    assert "paper/claims.toml leads outside the repository" in capsys.readouterr().err
    assert not prompt.exists()


@pytest.mark.parametrize("target", [".env", ":env", ".git/config"])
@pytest.mark.parametrize("linked", [True, False])
def test_a_manifest_read_from_a_file_git_keeps_out_stops_before_the_reviewer(
    repo, capsys, prompt, target, linked
):
    write(repo, {".gitignore": "?env\n", ".env": "dummy ignored\n", ":env": "dummy ignored\n"})
    if linked:
        (repo / "paper").mkdir()
        (repo / "paper/claims.toml").symlink_to(repo / target)
    else:
        with (repo / "lovell.toml").open("a", encoding="utf-8") as file:
            file.write(f'claims_manifest = "{target}"\n')

    assert main(["review"]) == 2
    assert f"is read from {target}" in capsys.readouterr().err
    assert not prompt.exists()


def test_a_manifest_linked_inside_the_repository_is_sent(repo, prompt):
    write(repo, {"claims/main.toml": "[[claim]]\n", "paper/main.tex": "text\n"})
    (repo / "paper/claims.toml").symlink_to("../claims/main.toml")

    assert main(["review"]) == 0
    assert "## paper/claims.toml\n\n[[claim]]\n" in prompt.read_text(encoding="utf-8")


def test_a_manifest_in_a_submodule_follows_the_rules_of_the_submodule(repo, capsys, prompt):
    paper = repo / "paper"
    paper.mkdir()
    git(paper, "init", "--quiet")
    commit(paper, {".gitignore": ".env\n", "claims.toml": "[[claim]]\n"})
    git(repo, "-c", "advice.addEmbeddedRepo=false", "add", "--all")
    git(repo, "commit", "--quiet", "--message", "submodule")

    assert main(["review"]) == 0
    assert "## paper/claims.toml\n\n[[claim]]\n" in prompt.read_text(encoding="utf-8")

    prompt.unlink()
    write(paper, {".env": "dummy text ignored\n"})
    (paper / "claims.toml").unlink()
    (paper / "claims.toml").symlink_to(".env")
    assert main(["review"]) == 2
    assert "is read from paper/.env" in capsys.readouterr().err
    assert not prompt.exists()


def test_a_repository_inside_an_ignored_folder_stays_private(repo, capsys, prompt):
    write(repo, {".gitignore": "private/\n", "private/clone/notes.toml": "dummy text ignored\n"})
    git(repo / "private/clone", "init", "--quiet")
    (repo / "paper").mkdir()
    (repo / "paper/claims.toml").symlink_to("../private/clone/notes.toml")

    assert main(["review"]) == 2
    assert "is read from private/clone/notes.toml" in capsys.readouterr().err
    assert not prompt.exists()


def test_the_name_of_an_untracked_link_cannot_forge_diff_lines(repo, prompt):
    (repo / "a\n+forged = 1").symlink_to("app.py")

    assert main(["review"]) == 0
    text = prompt.read_text(encoding="utf-8")
    assert "\n+forged" not in text
    assert '+++ "b/a\\n+forged = 1"\n' in text


def test_an_untracked_link_is_sent_as_a_link_and_never_followed(repo, prompt, outside):
    (repo / "folder").symlink_to(outside)
    (repo / "file.txt").symlink_to(outside / "claims.toml")

    assert main(["review"]) == 0
    text = prompt.read_text(encoding="utf-8")
    assert "dummy text" not in text
    for name, target in (("folder", outside), ("file.txt", outside / "claims.toml")):
        assert f"new file mode 120000\n--- /dev/null\n+++ b/{name}\n" in text
        assert f"\n+{target}\n\\ No newline at end of file\n" in text


def test_an_untracked_nested_repository_is_not_read(repo, prompt):
    write(repo, {"nested/null": "dummy text nested\n"})
    git(repo / "nested", "init", "--quiet")

    assert main(["review"]) == 0
    assert "dummy text" not in prompt.read_text(encoding="utf-8")


def test_the_diff_does_not_run_the_text_converters_a_change_selects(repo, prompt):
    git(repo, "config", "diff.dummy.textconv", "sed s/^/converted-/")
    write(repo, {".gitattributes": "*.py diff=dummy\n", "app.py": "a = 9\n", "new.py": "n = 1\n"})

    assert main(["review"]) == 0
    text = prompt.read_text(encoding="utf-8")
    assert "+a = 9\n" in text and "+n = 1\n" in text
    assert "converted-" not in text
