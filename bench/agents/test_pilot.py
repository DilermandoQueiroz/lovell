from pathlib import Path

import pilot
import pytest

TASKS = pilot.tasks("pilot")


@pytest.mark.parametrize("task", TASKS)
def test_the_reference_solution_resolves_each_task_and_doing_nothing_does_not(task):
    assert pilot.execute(task, "bare", "oracle", 0)["resolved"]
    assert not pilot.execute(task, "bare", "noop", 0)["resolved"]


def test_the_lovell_arm_gets_the_block_and_the_policy(tmp_path):
    pilot.prepare("slugify", "lovell", tmp_path)

    assert "## lovell" in (tmp_path / "AGENTS.md").read_text()
    assert pilot.CHECK in (tmp_path / "lovell.toml").read_text()


def test_gates_only_gets_the_policy_and_the_instruction_but_no_block(tmp_path):
    pilot.prepare("slugify", "gates-only", tmp_path)

    assert not (tmp_path / "AGENTS.md").exists()
    assert "lovell check" in pilot.prompt("slugify", "gates-only")
    assert "lovell check" not in pilot.prompt("slugify", "bare")


def test_added_comments_are_counted_in_every_arm(monkeypatch):
    def commenting(task: str, root: Path, _prompt: str, _env: dict) -> dict:
        pilot.oracle(task, root, _prompt, _env)
        source = root / "src" / "slug.py"
        source.write_text("# collapse runs of separators\n" + source.read_text())
        return {}

    monkeypatch.setitem(pilot.AGENTS, "commenting", commenting)

    result = pilot.execute("slugify", "bare", "commenting", 0)
    assert result["resolved"] and result["comment_findings"] == 1 and not result["gates_ok"]


def test_usage_sums_every_kind_of_token():
    spent = pilot.usage(
        {
            "usage": {"input_tokens": 10, "output_tokens": 5, "cache_read_input_tokens": 100},
            "total_cost_usd": 0.02,
            "num_turns": 3,
            "subtype": "success",
            "result": "done",
        }
    )

    assert spent["total_tokens"] == 115 and spent["cost_usd"] == 0.02 and spent["turns"] == 3


def test_paid_runs_skip_tasks_whose_issue_was_not_reviewed(monkeypatch, capsys):
    def refuse(*_args) -> dict:
        raise AssertionError("an unreviewed task reached the agent")

    monkeypatch.setitem(pilot.AGENTS, "claude", refuse)
    monkeypatch.setattr(pilot, "meta", lambda _task: {"reviewed": False})

    assert pilot.main(["run", "--agent", "claude", "--set", "corpus", "--task", "within"]) == 0
    assert "not reviewed" in capsys.readouterr().out
