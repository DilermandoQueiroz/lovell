import json

from conftest import commit, git, write

from lovell.cli import main


def test_a_clean_diff_prints_one_ok_line_and_exits_zero(repo, capsys):
    assert main(["check"]) == 0
    assert capsys.readouterr().out == "lovell check: ok\n"


def test_a_failing_gate_prints_cause_and_fix_and_exits_one(repo, capsys):
    (repo / "lovell.toml").write_text('check = "exit 1"\n', encoding="utf-8")

    assert main(["check"]) == 1
    assert capsys.readouterr().out.startswith("checks: `exit 1` exited 1 → ")


def test_json_output_has_a_versioned_schema(repo, capsys):
    (repo / "lovell.toml").write_text('check = "exit 1"\n', encoding="utf-8")

    main(["check", "--json"])
    result = json.loads(capsys.readouterr().out)

    assert result["version"] == 1
    assert result["ok"] is False
    assert set(result["findings"][0]) == {"gate", "cause", "fix", "path", "line", "detail"}


def test_a_config_error_exits_two(repo, capsys):
    (repo / "lovell.toml").write_text("unknown = 1\n", encoding="utf-8")

    assert main(["check"]) == 2
    assert "unknown key" in capsys.readouterr().err


def test_a_pin_on_another_version_exits_two_with_the_upgrade(repo, capsys, monkeypatch):
    monkeypatch.setattr("lovell.config.running_version", lambda: "0.3.1")
    commit(repo, {"lovell.toml": 'lovell = "0.4"\nfuture_gate = true\n'})

    assert main(["check", "--json"]) == 2
    assert json.loads(capsys.readouterr().out)["error"] == (
        "lovell.toml: pins lovell 0.4, running 0.3.1"
        " → run uvx --from 'lovell==0.4.*' lovell check, or raise the pin"
    )


def test_an_unknown_base_exits_two(repo, capsys):
    assert main(["check", "--base", "nope"]) == 2


def test_it_works_from_a_subdirectory(repo, capsys, monkeypatch):
    (repo / "sub").mkdir()
    monkeypatch.chdir(repo / "sub")

    assert main(["check"]) == 0


def test_a_json_error_is_structured(repo, capsys):
    assert main(["check", "--json", "--base", "nope"]) == 2

    result = json.loads(capsys.readouterr().out)
    assert result["ok"] is False
    assert "no merge base" in result["error"]


def test_emptying_the_scope_in_the_change_does_not_lift_it(repo, capsys):
    git(repo, "switch", "--quiet", "main")
    commit(repo, {"lovell.toml": 'scope = ["src/"]\n'})
    git(repo, "switch", "--quiet", "work")
    git(repo, "merge", "--quiet", "main")
    write(repo, {"lovell.toml": "", "outside.py": "x = 1\n"})

    assert main(["check"]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert [line.split(" → ")[0] for line in lines] == [
        "lovell.toml scope: changed outside the scope",
        "outside.py scope: changed outside the scope",
    ]
