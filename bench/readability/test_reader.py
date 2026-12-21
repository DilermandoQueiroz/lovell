import json
import tomllib
from pathlib import Path

import build
import project
import pytest
import reader

TINY = Path(__file__).parent / "fixtures" / "tiny"


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    root = tmp_path_factory.mktemp("build") / "tiny"
    root.mkdir()
    for name, content in build.build(build.load(TINY)).items():
        (root / name).write_text(content, encoding="utf-8")
    return root


def finding(quote="", note="", kind="two_names"):
    return {"kind": kind, "quote": quote, "note": note}


def test_a_planted_string_in_the_quote_or_note_matches_case_insensitively():
    assert reader.matches(finding(quote="Is Specificity the same?"), ["specificity"])
    assert reader.matches(finding(note="probe gap seems to mean selectivity"), ["Probe gap"])
    assert not reader.matches(finding(quote="selectivity", note="unclear"), ["specificity"])


def test_a_quote_inside_a_planted_string_matches_only_from_twenty_characters():
    planted = ["For Tarnet layer 0, Accuracy is 93.1; for Tarnet layer 0, Control is 75.4."]
    assert reader.matches(finding(quote="for tarnet layer 0, accuracy is 93.1"), planted)
    assert len("Accuracy is 93.1") < reader.SHORTEST
    assert not reader.matches(finding(quote="Accuracy is 93.1"), planted)
    assert not reader.matches(finding(quote=""), planted)


def test_the_planted_quotes_of_the_tiny_reference_match_a_verbatim_finding(built):
    for name, quotes in reader.manifest(built).items():
        for quote in quotes:
            assert reader.matches(finding(quote=quote), quotes), name


def events(*lines):
    return "\n".join(json.dumps(line) for line in lines)


def test_parse_keeps_the_last_answer_and_sums_usage_over_turns():
    answer = {"findings": [finding("run A"), {"kind": "style", "quote": "x", "note": ""}]}
    stdout = events(
        {"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 2}},
        {"type": "item.completed", "item": {"type": "agent_message", "text": "thinking"}},
        {"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(answer)}},
        {"type": "turn.completed", "usage": {"input_tokens": 5, "output_tokens": 1}},
    )
    result = reader.parse(stdout + "\nnot json")
    assert result["findings"] == [finding("run A")]
    assert result["error"] is None
    assert result["usage"] == {"input_tokens": 15, "output_tokens": 3}


@pytest.mark.parametrize(
    ("message", "error"),
    [(None, "no answer"), ("no json here", "answer is not JSON"), ("[1]", "answer is not JSON")],
)
def test_parse_reports_an_unusable_answer(message, error):
    item = {"type": "agent_message", "text": message} if message else {}
    result = reader.parse(events({"type": "item.completed", "item": item}))
    assert result["error"] == error and result["findings"] == []


def test_cost_prices_cached_input_apart_from_fresh_input():
    usage = {"input_tokens": 1_000_000, "cached_input_tokens": 400_000, "output_tokens": 10_000}
    expected = 0.6 * reader.PRICES["input"] + 0.4 * reader.PRICES["cached_input"]
    assert reader.cost(usage) == pytest.approx(expected + 0.01 * reader.PRICES["output"])


def test_every_arm_shares_the_answer_format_and_only_fresh_and_context_get_the_reader_prompt():
    body, answer = reader.instructions()
    prompts = {arm: reader.prompt(arm, "PAPER") for arm in reader.ARMS}
    for text in prompts.values():
        assert answer in text and text.endswith("## Paper\n\nPAPER")
    assert prompts["bare"].startswith(reader.BARE) and body not in prompts["bare"]
    assert prompts["fresh"].startswith(body) and reader.CONTEXT not in prompts["fresh"]
    assert reader.CONTEXT in prompts["context"]


def run(reference, text, arm, findings, error=None):
    return {
        "reference": reference,
        "text": text,
        "arm": arm,
        "findings": findings,
        "error": error,
        "cost_usd": 0.1,
    }


def test_score_counts_variants_with_a_match_and_every_finding_on_clean_texts():
    manifests = {"r": {"D1": ["specificity"], "D2": ["selectivity"]}}
    runs = [
        run("r", "D1", "fresh", [finding("specificity"), finding("noise")]),
        run("r", "D2", "fresh", [finding("noise")]),
        run("r", "reference", "fresh", [finding("a"), finding("b")]),
        run("r", "K1", "fresh", []),
        run("r", "K2", "fresh", [], error="no answer"),
    ]
    table = reader.score(runs, manifests)["fresh"]
    assert table["recall"] == 0.5
    assert table["recall_by_degradation"]["D1"] == 1.0
    assert table["false_alarms_per_text"] == 1.0
    assert table["false_alarms_by_text"]["K2"] is None
    assert table["calls"] == 5 and table["failed"] == 1


def arms(fresh, context, bare, alarms=0.5):
    row = {"false_alarms_per_text": alarms}
    return {
        "fresh": {**row, "recall": fresh},
        "context": {**row, "recall": context},
        "bare": {**row, "recall": bare},
    }


@pytest.mark.parametrize(
    ("table", "outcome"),
    [
        (arms(0.8, 0.6, 0.5), "held"),
        (arms(0.5, 0.4, 0.3), "not held, not refuted"),
        (arms(0.8, 0.6, 0.5, alarms=2), "not held, not refuted"),
        (arms(0.7, 0.7, 0.3), "refuted"),
        (arms(0.8, 0.5, 0.9), "refuted"),
    ],
)
def test_verdict_follows_the_preregistered_prediction(table, outcome):
    assert reader.verdict(table)["verdict"] == outcome


def test_the_project_tree_names_every_term_its_avoid_names_and_the_codenames(built):
    files = project.load(built)
    assert project.load(built) == files
    glossary = files["GLOSSARY.md"]
    terms = tomllib.loads((built / "terms.toml").read_text(encoding="utf-8"))["term"]
    for term in terms:
        assert term["name"] in glossary
        for alias in term["avoid"]:
            assert alias in glossary
    assert f"`run A`: {terms[1]['name']}" in glossary
    assert f"`cfg-B`: {terms[2]['name']}" in glossary
    notes = [content for name, content in files.items() if name.startswith("notes/")]
    assert notes and all("run A" in note and "cfg-B" in note for note in notes)
    assert "Goal:" in files["README.md"]


def test_write_puts_the_tree_under_its_root(tmp_path, built):
    project.write(project.load(built), tmp_path)
    assert (tmp_path / "notes" / "01.md").is_file() and (tmp_path / "GLOSSARY.md").is_file()
