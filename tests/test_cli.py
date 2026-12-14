import json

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


def test_an_unknown_base_exits_two(repo, capsys):
    assert main(["check", "--base", "nope"]) == 2


def test_it_works_from_a_subdirectory(repo, capsys, monkeypatch):
    (repo / "sub").mkdir()
    monkeypatch.chdir(repo / "sub")

    assert main(["check"]) == 0
