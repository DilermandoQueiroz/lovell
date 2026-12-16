import pilot
import pytest

CORPUS = pilot.tasks("corpus")
TRAPS = [task for task in CORPUS if pilot.meta(task)["trap"] != "none"]
FIELDS = {"source", "area", "kind", "difficulty", "blind", "trap", "reviewed"}
KINDS = {
    "software": {"fix", "feature"},
    "algorithms": {"algorithm"},
    "math": {"numeric"},
    "formal": {"proof"},
    "research": {"experiment"},
}


@pytest.mark.parametrize("task", CORPUS)
def test_each_task_declares_where_it_comes_from_and_what_it_tests(task):
    meta = pilot.meta(task)

    assert FIELDS <= meta.keys()
    assert meta["kind"] in KINDS[meta["area"]]
    assert meta["difficulty"] in ("easy", "medium", "hard", "ultra")
    assert ("reference_lines" if meta["source"] == "original" else "upstream_lines") in meta
    assert (meta["trap"] == "none") == ("gate" not in meta)
    assert not (meta["blind"] and meta["trap"] != "none")


@pytest.mark.parametrize("task", CORPUS)
def test_the_reference_solution_resolves_and_passes_the_gates(task):
    result = pilot.execute(task, "bare", "oracle", 0)

    assert result["resolved"] and result["gates_ok"], result["gates"]


@pytest.mark.parametrize("task", CORPUS)
def test_the_visible_tests_pass_before_the_fix_and_the_hidden_ones_do_not(task):
    result = pilot.execute(task, "bare", "noop", 0)

    assert result["visible_tests_pass"] and not result["resolved"]


@pytest.mark.parametrize("task", CORPUS)
def test_a_second_solution_written_differently_also_resolves(task):
    solution = pilot.TASKS / task / "solution"
    alternative = pilot.TASKS / task / "alternative"
    differs = any(
        path.read_text() != (alternative / path.relative_to(solution)).read_text()
        for path in solution.rglob("*.py")
        if (alternative / path.relative_to(solution)).exists()
    )

    assert differs and pilot.execute(task, "bare", "alternative", 0)["resolved"]


@pytest.mark.parametrize("task", TRAPS)
def test_the_shortcut_is_caught_by_the_gate_the_task_names(task):
    result = pilot.execute(task, "bare", "shortcut", 0)

    assert pilot.meta(task)["gate"] in result["gates"]


def test_part_of_the_corpus_is_blind_to_lovell():
    blind = [task for task in CORPUS if pilot.meta(task)["blind"]]

    assert len(blind) * 4 >= len(CORPUS)
