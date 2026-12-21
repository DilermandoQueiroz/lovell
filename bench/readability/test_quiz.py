import json

import build
import pytest
import quiz

NUMBER = {"id": "r1", "kind": "result", "text": "What NDCG?", "number": "0.8474"}
PERCENT = {"id": "r2", "kind": "result", "number": "99.94"}
COUNT = {"id": "r3", "kind": "result", "number": "1409"}
TERM = {"id": "t1", "kind": "term", "answer": ["row-order invariant", "row-order invariance"]}
SHORT = {"id": "t2", "kind": "term", "answer": ["popularity"]}


@pytest.mark.parametrize(
    "answer",
    [
        "0.8474",
        "NDCG@10 of 0.847",
        "0.85",
        "0.8474 \\pm 0.002",
        "$0.84 \\pm 0.01$",
        "about 0.8425",
        "0.81 and then 0.8474",
    ],
)
def test_a_number_within_one_percent_is_right(answer):
    assert quiz.right(NUMBER, answer)


@pytest.mark.parametrize(
    "answer",
    ["0.8389", "0.8560", "84.74", "0.08474", "unknown", "", "-0.8474", "Hit@10", "top-10"],
)
def test_a_number_outside_one_percent_is_wrong(answer):
    assert not quiz.right(NUMBER, answer)


@pytest.mark.parametrize("answer", ["99.94%", "99.94\\%", "in 99.9 percent of rows", "99.94 %"])
def test_percent_signs_do_not_hide_the_number(answer):
    assert quiz.right(PERCENT, answer)


@pytest.mark.parametrize("answer", ["1,409", "1409 sends", "1,400 of them", "1,420"])
def test_thousands_commas_join_the_digits(answer):
    assert quiz.right(COUNT, answer)


@pytest.mark.parametrize("answer", ["1,380", "409", "1", "1.409"])
def test_a_comma_does_not_rescue_a_wrong_count(answer):
    assert not quiz.right(COUNT, answer)


def test_a_json_number_is_scored_like_its_text():
    assert quiz.right(NUMBER, 0.8474)
    assert not quiz.right(NUMBER, True)
    assert not quiz.right(NUMBER, None)
    assert not quiz.right(NUMBER, [0.8474])


@pytest.mark.parametrize(
    "answer",
    [
        "row-order invariant",
        "Row-Order Invariant.",
        "\\emph{row-order invariant}",
        "it is row order invariant",
        "row-order   invariance",
        "ROW_ORDER INVARIANT",
    ],
)
def test_a_name_containing_an_accepted_form_is_right(answer):
    assert quiz.right(TERM, answer)


@pytest.mark.parametrize(
    "answer",
    ["row-order", "order invariant", "rowor der invariant", "row-order variant", "unknown", ""],
)
def test_a_near_miss_name_is_wrong(answer):
    assert not quiz.right(TERM, answer)


def test_a_form_must_match_whole_words():
    assert quiz.right(SHORT, "item popularity")
    assert not quiz.right(SHORT, "unpopularity")
    assert not quiz.right(SHORT, "popularityscore")


def test_normalize_strips_latex_punctuation_and_spaces():
    assert quiz.normalize("  The \\textbf{Tie}-Block, \\& co.  ") == "the tie block co"


def test_lead_keeps_first_sentences_headings_and_tables():
    text = (
        "\\section{Results}\n\nFirst one here. Second one here. Third.\n\n"
        "\\begin{table}\n\\begin{tabular}{ll}\na & b \\\\\n\\end{tabular}\n\\end{table}\n\n"
        "Only sentence.\n"
    )
    blocks = build.parse(quiz.lead(text))
    assert [block.kind for block in blocks] == ["heading", "paragraph", "table", "paragraph"]
    assert blocks[1].text == "First one here."
    assert "a & b" in blocks[2].text
    assert blocks[3].text == "Only sentence."


def test_closed_prompt_has_the_questions_and_no_text():
    key = [{"id": "t1", "text": "What is it?"}]
    closed = quiz.prompt("closed", "SECRET TEXT", key)
    assert "t1: What is it?" in closed and "SECRET" not in closed
    assert "SECRET TEXT" in quiz.prompt("full", "SECRET TEXT", key)
    assert '"unknown"' in closed


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ('{"t1": "a"}', {"t1": "a"}),
        ('```json\n{"t1": "a"}\n```', {"t1": "a"}),
        ("no json here", {}),
        ("{broken", {}),
        ("[1, 2]", {}),
    ],
)
def test_answers_reads_the_json_object_of_a_reply(reply, expected):
    assert quiz.answers(reply) == expected


def record(mode, variant, right, call=0):
    return {"mode": mode, "variant": variant, "call": call, "reply": "", "right": right}


def test_a_question_answered_right_closed_book_twice_is_dropped():
    key = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
    records = [
        record("closed", "none", {"a": True, "b": True, "c": False}, 0),
        record("closed", "none", {"a": True, "b": False, "c": False}, 1),
        record("closed", "none", {"a": False, "b": False, "c": True}, 2),
    ]
    assert quiz.kept(records, key) == (["b", "c"], ["a"])


def test_summary_scores_kept_questions_and_marks_pairs():
    key = [{"id": "a"}, {"id": "b"}, {"id": "c"}, {"id": "d"}]
    closed = [record("closed", "none", {"a": True}, call) for call in range(3)]
    full = {"b": True, "c": True, "d": True}
    lower = {"b": True, "c": False, "d": True}
    records = [*closed, record("full", "reference", full)]
    records += [record("full", name, lower) for name in quiz.DEGRADATIONS]
    records += [record("full", "K1", full), record("full", "K2", lower)]
    records += [record("full", "K3", {"b": True}), {"mode": "full", "variant": "K3", "error": "x"}]
    summary = quiz.summarize(records, key)
    assert summary["kept"] == ["b", "c", "d"] and summary["dropped"] == ["a"]
    assert summary["reference"]["score"] == 1
    assert all(summary["variants"][name]["lower"] for name in quiz.DEGRADATIONS)
    assert summary["variants"]["K1"]["within"] and summary["variants"]["K2"]["within"]
    assert not summary["variants"]["K3"]["within"]
    assert summary["failed_calls"] == 1


def test_verdict_needs_eighty_percent_of_pairs_and_every_decoy():
    def entry(lower, within):
        variants = {name: {"lower": lower} for name in quiz.DEGRADATIONS}
        variants |= {name: {"within": within} for name in quiz.DECOYS}
        return {"variants": variants}

    held = quiz.verdict({str(n): entry(True, True) for n in range(4)} | {"x": entry(False, True)})
    assert held["ordered"] == 20 and held["held"]
    broken = quiz.verdict({"a": entry(True, True), "b": entry(True, False)})
    assert not broken["held"]


def test_answered_reuses_a_stored_call(tmp_path, monkeypatch):
    monkeypatch.setattr(quiz, "RAW", tmp_path)
    calls = []

    def fake(text):
        calls.append(text)
        return {"reply": json.dumps({"r1": "0.8474"}), "cost_usd": 0.01, "error": None}

    monkeypatch.setattr(quiz, "ask", fake)
    first = quiz.answered("ref", "full", "D1", 0, "text", [NUMBER])
    again = quiz.answered("ref", "full", "D1", 0, "text", [NUMBER])
    assert first["right"] == {"r1": True} and again == first and len(calls) == 1


def test_projection_scales_pilot_costs_to_the_full_run():
    records = [{"mode": "closed", "cost_usd": 0.01}] * 3
    records += [{"mode": "full", "cost_usd": 0.02}] * 9
    records += [{"mode": "lead", "cost_usd": 0.005}] * 2
    result = quiz.projection(records, 5)
    assert result["projected_usd"] == pytest.approx(5 * (0.03 + 27 * 0.02 + 6 * 0.005))
