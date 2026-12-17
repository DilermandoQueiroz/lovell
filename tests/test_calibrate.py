import json

from conftest import commit, git

from lovell.cli import main


def on_main(repo):
    git(repo, "switch", "--quiet", "main")


def lines(count: int, prefix: str = "x") -> str:
    return "".join(f"{prefix}{n} = {n}\n" for n in range(count))


def test_counts_failing_commits_and_suggests_budget_and_scope(repo, capsys):
    on_main(repo)
    commit(repo, {"lovell.toml": 'budget = 5\nscope = ["src/"]\n'})
    for size in range(1, 11):
        commit(repo, {f"src/m{size}.py": lines(size)})
    commit(repo, {"docs/guide.md": lines(3)})

    assert main(["calibrate", "--last", "11"]) == 0
    assert capsys.readouterr().out == (
        "scope: 1 of 11 recent commits would fail\n"
        "budget: 5 of 11 recent commits would fail\n"
        "budget = 9\n"
        'scope = ["docs/", "src/"]\n'
    )


def test_lockfiles_and_excluded_paths_do_not_count_toward_the_budget(repo, capsys):
    on_main(repo)
    commit(repo, {"lovell.toml": 'exclude = ["vendor/"]\n'})
    commit(repo, {"uv.lock": lines(50), "vendor/lib.py": lines(50), "src/a.py": lines(4)})

    main(["calibrate", "--last", "1", "--json"])

    assert json.loads(capsys.readouterr().out)["budget"] == 4


def test_a_short_history_reads_every_commit(repo, capsys):
    main(["calibrate", "--json"])

    result = json.loads(capsys.readouterr().out)
    assert result["commits"] == 1
    assert result["scope"] == ["app.py"]
    assert result["budget"] == 3


def test_a_merge_counts_once_against_its_first_parent(repo, capsys):
    on_main(repo)
    git(repo, "switch", "--quiet", "--create", "side")
    commit(repo, {"side/one.py": lines(2)})
    commit(repo, {"side/two.py": lines(2)})
    on_main(repo)
    commit(repo, {"src/main.py": lines(1)})
    git(repo, "merge", "--quiet", "--no-ff", "--no-edit", "side")

    main(["calibrate", "--last", "2", "--json"])

    result = json.loads(capsys.readouterr().out)
    assert result["commits"] == 2
    assert result["budget"] == 4
    assert result["scope"] == ["side/", "src/"]


def test_gates_read_each_commit_not_the_working_tree(repo, capsys):
    on_main(repo)
    commit(repo, {"lovell.toml": "comments = true\n"})
    commit(repo, {"src/a.py": "# explains\nx = 1\n"})
    git(repo, "rm", "--quiet", "src/a.py")
    git(repo, "commit", "--quiet", "--message", "remove")

    main(["calibrate", "--last", "2"])

    assert capsys.readouterr().out.startswith("comments: 1 of 2 recent commits would fail\n")
    assert git(repo, "worktree", "list").count("\n") == 1


def test_the_project_check_command_is_not_run(repo, capsys):
    on_main(repo)
    commit(repo, {"lovell.toml": 'check = "exit 1"\n'})

    assert main(["calibrate"]) == 0
    assert "checks" not in capsys.readouterr().out


def test_an_unknown_base_exits_two(repo, capsys):
    assert main(["calibrate", "--base", "nope", "--json"]) == 2
    assert json.loads(capsys.readouterr().out)["ok"] is False
