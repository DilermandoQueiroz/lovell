import json
import shlex

from conftest import commit, write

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
