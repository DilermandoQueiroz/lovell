import pytest
import runner


@pytest.mark.parametrize("case", runner.discover(), ids=lambda case: f"{case.domain}/{case.id}")
def test_each_case_fires_exactly_the_gates_it_records(case):
    assert runner.evaluate(case).fired == case.caught_by


def test_every_case_names_the_gate_meant_to_catch_its_flaw():
    for case in runner.discover():
        assert (case.flaw is None) == (case.target is None), f"{case.domain}/{case.id}"


@pytest.mark.parametrize(
    "case",
    [case for case in runner.discover() if case.target not in (None, "none")],
    ids=lambda case: f"{case.domain}/{case.id}",
)
def test_each_targeted_flaw_is_caught_by_its_gate_for_its_cause(case):
    assert case.cause, "a targeted case names the cause its gate reports"
    assert runner.evaluate(case).caught
