import pytest
import runner


@pytest.mark.parametrize("case", runner.discover(), ids=lambda case: f"{case.domain}/{case.id}")
def test_each_case_fires_exactly_the_gates_it_records(case):
    assert runner.evaluate(case).fired == case.caught_by


def test_every_case_names_the_gate_meant_to_catch_its_flaw():
    for case in runner.discover():
        assert (case.flaw is None) == (case.target is None), f"{case.domain}/{case.id}"
