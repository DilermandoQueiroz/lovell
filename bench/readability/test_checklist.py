import json
from pathlib import Path

import build
import checklist
import pytest

TINY = Path(__file__).parent / "fixtures" / "tiny"
HAIKU, SONNET = checklist.MODELS


@pytest.fixture(scope="module")
def files():
    return build.build(build.load(TINY))


def record(case, model, lead="yes", topics="one"):
    return {"case": case.id, "model": model, "answers": {"lead": lead, "topics": topics}}


def test_eligible_paragraphs_have_three_sentences_and_are_not_captions():
    text = "\n\n".join(
        [
            "\\section{One. Two. Three.}",
            "One. Two. Three.",
            "Only one. And two.",
            "Figure 1: One. Two. Three.",
            "Figure 2 shows one. Two. Three.",
            "\\begin{table}\nOne. Two. Three.\n\\end{table}",
        ]
    )
    assert checklist.eligible(text) == ["One. Two. Three.", "Figure 2 shows one. Two. Three."]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("No values, only ResNet50 and layer1.", 0),
        ("It reaches 97.3 against 73.8.", 2),
        ("It reaches $0.73 \\pm 0.01$ or 0.73 ± 0.01.", 4),
        ("After 1,000 steps it falls by −0.5.", 2),
    ],
)
def test_numbers_are_counted_as_written(text, expected):
    assert checklist.number_count(text) == expected


def test_seven_numbers_are_flagged_and_six_are_not():
    six = checklist.Case("r", "reference", 0, "1 2 3 4 5 6")
    seven = checklist.Case("r", "reference", 1, "1 2 3 4 5 6 7")
    assert not checklist.flags("N", six, "code", {})
    assert checklist.flags("N", seven, "code", {})


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        (["no", "yes", "no"], "no"),
        (["yes", "yes", "no"], "yes"),
        (["no", "no", None], "no"),
        (["yes", "no", None], None),
        (["no", None, None], None),
        ([], None),
    ],
)
def test_majority_needs_more_than_half_of_the_calls(given, expected):
    assert checklist.majority(given) == expected


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ('{"lead": "yes", "topics": "several"}', {"lead": "yes", "topics": "several"}),
        ('```json\n{"lead": "No", "topics": "one"}\n```', {"lead": "no", "topics": "one"}),
        ('{"lead": "partly"}', {"lead": None, "topics": None}),
        ("I cannot tell.", {"lead": None, "topics": None}),
    ],
)
def test_replies_are_parsed_and_unknown_answers_dropped(reply, expected):
    assert checklist.parsed(reply) == expected


def test_positives_are_the_degraded_paragraphs(files):
    found = checklist.positives(files)
    quotes = {
        entry["id"]: entry["quotes"]
        for entry in build.tomllib.loads(files["manifest.toml"])["variant"]
    }
    assert {check: len(texts) for check, texts in found.items()} == {"L": 5, "O": 3, "N": 1}
    for text, moved in zip(found["L"], quotes["D4"], strict=True):
        assert build.sentences(text)[-1] == moved
        assert text not in files["reference.tex"]
    assert found["O"] == quotes["D6"] and found["N"] == quotes["D5"]


def test_a_positive_that_cannot_be_found_is_an_error(files):
    with pytest.raises(build.BuildError, match="D6: 0 paragraphs match"):
        checklist.positives({**files, "D6.tex": files["reference.tex"]})


def test_each_corpus_reference_gives_its_planned_positives():
    for directory in build.discover():
        found = checklist.positives(build.build(build.load(directory)))
        assert {check: len(texts) for check, texts in found.items()} == {"L": 5, "O": 3, "N": 1}


def test_score_gives_recall_false_alarms_and_verdicts():
    planted = [checklist.Case("a", "L", index, f"l{index}") for index in range(5)]
    merged = [checklist.Case("b", "O", index, f"o{index}") for index in range(5)]
    dumped = [checklist.Case("a", "N", 0, "1 2 3 4 5 6 7")]
    clean = [
        checklist.Case(name, "reference", index, "text") for name in "ab" for index in range(5)
    ]
    found = [*planted, *merged, *dumped, *clean]
    records = []
    for _ in range(3):
        records += [record(case, HAIKU, "no" if case.index else "yes") for case in planted]
        records += [record(case, HAIKU, topics="several") for case in merged]
        records += [
            record(clean[0], HAIKU, "no", "several"),
            record(clean[1], HAIKU, "yes", "several"),
        ]
        records += [record(case, HAIKU) for case in clean[2:]]
        records += [record(case, SONNET) for case in (*planted, *merged, *clean)]
    result = checklist.score(found, records)
    lead = result["L"]["readers"][HAIKU]
    assert lead["total"]["recall"] == 0.8 and lead["total"]["false_alarm_rate"] == 0.1
    assert lead["references"]["a"]["false_alarm_rate"] == 0.2
    assert lead["references"]["b"]["recall"] is None
    assert result["L"]["held"] and result["L"]["missed"] == ["a/L/0"]
    assert result["O"]["readers"][HAIKU]["total"]["recall"] == 1.0
    assert not result["O"]["held"]
    assert [case["index"] for case in result["O"]["to_label"]] == [0, 1]
    assert result["L"]["readers"][SONNET]["total"]["caught"] == 0
    assert result["N"]["held"] and list(result["N"]["readers"]) == ["code"]


def test_calls_are_stored_reused_and_asked_again_when_the_paragraph_changes(tmp_path, monkeypatch):
    prompts = []

    def fake(prompt, model):
        prompts.append((prompt, model))
        return {"reply": '{"lead": "no", "topics": "one"}', "cost_usd": 0.5, "error": None}

    monkeypatch.setattr(checklist.quiz, "ask", fake)
    case = checklist.Case("a", "reference", 0, "One. Two. Three.")
    first = checklist.collect([case], 2, "c", tmp_path)
    again = checklist.collect([case], 2, "c", tmp_path)
    assert again == first and len(prompts) == 4
    assert first[0]["answers"] == {"lead": "no", "topics": "one"}
    changed = checklist.Case("a", "reference", 0, "Four. Five. Six.")
    checklist.collect([changed], 1, "c", tmp_path)
    assert len(prompts) == 6


def test_a_failed_call_is_not_stored(tmp_path, monkeypatch):
    monkeypatch.setattr(checklist.quiz, "ask", lambda prompt, model: {"error": "timed out"})
    case = checklist.Case("a", "reference", 0, "One. Two. Three.")
    assert checklist.collect([case], 1, "c", tmp_path)[0]["error"] == "timed out"
    assert checklist.stored(tmp_path) == {}


def test_projection_scales_the_mean_call_to_every_case():
    case = checklist.Case("a", "reference", 0, "text")
    records = [
        record(case, HAIKU) | {"cost_usd": 0.01},
        record(case, SONNET) | {"cost_usd": 0.03},
    ]
    assert checklist.projection(records, 10)["projected_usd"] == pytest.approx(1.2)


@pytest.mark.parametrize("pilot", [None, 5.0])
def test_run_refuses_without_a_pilot_under_budget(tmp_path, monkeypatch, pilot):
    monkeypatch.setattr(checklist, "RESULTS", tmp_path)
    monkeypatch.setattr(checklist, "collect", lambda *_: pytest.fail("called a model"))
    if pilot is not None:
        (tmp_path / checklist.PILOT).write_text(json.dumps({"projected_usd": pilot}))
    assert checklist.main(["run"]) == 1
