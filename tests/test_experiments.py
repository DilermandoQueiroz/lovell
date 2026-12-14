import pytest

from lovell.experiments import digest, prediction, valid_name

README = """# Cache

## Question

Does caching help?

## Prediction

Latency drops by 30%.   

## Refuted if

It drops by less than 10%.
"""


def test_the_prediction_is_both_sections_trimmed():
    assert prediction(README) == (
        "Prediction\nLatency drops by 30%.\nRefuted if\nIt drops by less than 10%."
    )


def test_other_sections_do_not_change_the_digest():
    edited = README.replace("Does caching help?", "Does a cache help?")

    assert digest(edited) == digest(README)


def test_a_changed_prediction_changes_the_digest():
    assert digest(README.replace("30%", "20%")) != digest(README)


@pytest.mark.parametrize(
    "readme",
    [
        "## Prediction\n\nIt helps.\n",
        "## Prediction\n\nIt helps.\n\n## Refuted if\n\n   \n",
        "No sections at all.\n",
    ],
)
def test_a_missing_or_empty_section_means_no_prediction(readme):
    assert prediction(readme) is None
    assert digest(readme) is None


@pytest.mark.parametrize(
    ("name", "valid"),
    [("cache-speedup", True), ("v1.2_b", True), ("..", False), ("a/b", False), ("", False)],
)
def test_experiment_names(name, valid):
    assert valid_name(name) is valid
