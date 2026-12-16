import json
from xml.etree import ElementTree

import plot
import pytest
import record


def point(label, caught, total, gaps_open, gaps_total, comments=None):
    layer_b = None if comments is None else {"commit": "abc1234", "arms": {"comments": comments}}
    return {
        "date": "2026-12-15",
        "version": "0.2.0",
        "commit": "abc1234",
        "label": label,
        "layer_a": {
            "targeted": {"caught": caught, "total": total},
            "gaps": {"open": gaps_open, "total": gaps_total},
            "decoys": {"flagged": 0, "total": 10},
        },
        "layer_b": layer_b,
    }


def test_caught_counts_only_targeted_flaws_caught_for_their_cause():
    assert plot.caught(point("a", 29, 29, 7, 7)) == pytest.approx(29 / 36)
    assert plot.caught(point("b", 31, 36, 3, 5)) == pytest.approx(31 / 41)


def test_points_without_friction_sit_at_the_last_measured_value_and_are_marked():
    points = [point("a", 1, 1, 0, 0, 0.5), point("b", 1, 1, 0, 0), point("c", 1, 1, 0, 0, 0.3)]

    assert plot.frictions(points, "comments") == [(0.5, True), (0.5, False), (0.3, True)]


def test_scale_maps_the_domain_onto_the_range_and_centres_a_flat_domain():
    assert plot.scale(0.5, (0.0, 1.0), (100.0, 300.0)) == 200.0
    assert plot.scale(0.7, (0.7, 0.7), (100.0, 300.0)) == 200.0


def test_ticks_cover_the_domain_with_round_steps():
    low, high, size = plot.domain([0.806, 0.884])

    marks = plot.ticks(low, high, size)
    assert marks[0] <= 0.806 and marks[-1] >= 0.884
    assert len(marks) <= 7


def test_render_draws_every_point_labels_the_latest_and_legends_missing_friction():
    points = [point("v0.2.0", 29, 29, 7, 7, 0.51), point("fixes round 1", 36, 36, 5, 5)]

    svg = plot.render(points)

    assert svg.count("<title>") == 2
    assert "fixes round 1" in svg and "v0.2.0" in svg
    assert "friction not re-measured" in svg
    assert 'stroke-dasharray="4 4"' in svg


def test_render_refuses_an_empty_history():
    with pytest.raises(ValueError):
        plot.render([])


def test_layer_b_rates_ignore_pull_requests_that_failed_to_replay():
    results = {
        "lovell": {"commit": "45a576ef6459"},
        "arms": {"comments": {}},
        "pulls": [
            {"arms": {"comments": {"findings": [{"gate": "comments"}]}}},
            {"arms": {"comments": {"findings": []}}},
            {"arms": {"comments": {"error": "clone failed"}}},
        ],
    }

    assert record.rates(results) == {"commit": "45a576e", "arms": {"comments": 0.5}}


def test_history_round_trips_through_load(tmp_path):
    path = tmp_path / "history.jsonl"
    path.write_text(json.dumps(point("a", 1, 1, 0, 0, 0.2)) + "\n\n", encoding="utf-8")

    assert [entry["label"] for entry in plot.load(path)] == ["a"]


def test_render_is_well_formed_xml():
    points = [point("v0.2.0", 29, 29, 7, 7, 0.51), point("fixes round 1", 36, 36, 5, 5)]

    root = ElementTree.fromstring(plot.render(points))

    assert root.tag.endswith("svg")


def test_the_chart_says_whether_every_version_was_scored_on_the_same_cases():
    same = [point("a", 1, 1, 0, 0, 0.2), point("b", 1, 1, 0, 0, 0.1)]
    for entry in same:
        entry["layer_a"]["corpus"] = "abc1234"

    assert "abc1234" in plot.render(same)
    same[0]["layer_a"]["corpus"] = "def5678"
    assert "record.py --rescore" in plot.render(same)
