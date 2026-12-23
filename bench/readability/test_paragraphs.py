import hashlib
import json
import tomllib
from fractions import Fraction

import build
import paragraphs
import pytest

JUDGE, OTHER = paragraphs.MODELS
CLEAN = {"promise": "a result", "delivered": "yes", "disconnected": []}


@pytest.fixture(scope="module")
def corpus():
    return paragraphs.sources()


@pytest.fixture(scope="module")
def found(corpus):
    return paragraphs.pairs(corpus)


def answers(text, **changes):
    return {**CLEAN, "conclusion": build.sentences(text)[-1], **changes}


def replies(corpus, found, bad):
    return [
        {
            "case": case.id,
            "model": model,
            "answers": answers(case.text, **({"conclusion": ""} if bad(case) else {})),
        }
        for case in paragraphs.cases(corpus, found)
        for model in paragraphs.MODELS
        for _ in range(paragraphs.CALLS)
    ]


def test_sources_are_fresh_licensed_and_unchanged():
    old = {
        tomllib.loads((path / "source.toml").read_text(encoding="utf-8"))["url"]
        for path in build.discover()
    }
    directories = build.discover(paragraphs.CORPUS)
    assert len(directories) == 10
    for directory in directories:
        source = tomllib.loads((directory / "source.toml").read_text(encoding="utf-8"))
        text = (directory / "original.tex").read_bytes()
        assert source["license"] == "CC-BY-4.0" and source["authors"]
        assert source["url"] not in old
        assert source["sha256"] == hashlib.sha256(text).hexdigest()


def test_every_damage_has_ten_pairs_and_no_paragraph_is_used_twice(corpus, found):
    kinds = [pair.damage for pair in found]
    assert {kind: kinds.count(kind) for kind in kinds} == dict.fromkeys(paragraphs.DAMAGES, 10)
    used = [
        (entry["source"], entry[name])
        for entry in paragraphs.load()
        for name in ("paragraph", "donor")
        if name in entry
    ]
    drawn = [(source, i) for source, texts in corpus.items() for i in paragraphs.singles(texts)]
    assert len(drawn) == 60
    assert len(set(used + drawn)) == len(used) + len(drawn)


def test_each_damage_does_only_what_it_says(found):
    for pair in found:
        before, after = build.sentences(pair.original), build.sentences(pair.damaged)
        if pair.damage == "context":
            assert len(after) >= 3 and before[-len(after) :] == after
        elif pair.damage == "conclusion":
            assert len(after) >= 3 and before[: len(after)] == after
        elif pair.damage == "shuffle":
            assert sorted(before) == sorted(after) and before[0] != after[0]
            kept = zip(before, before[1:], strict=False)
            assert not set(kept) & set(zip(after, after[1:], strict=False))
        else:
            assert after[: len(before)] == before and len(after) - len(before) in (1, 2)
        assert pair.original != pair.damaged


def test_the_draw_is_stable_balanced_and_has_five_pairs_per_damage(found):
    drawn = paragraphs.draw(found)
    assert drawn == paragraphs.draw(found)
    kinds = [rated.pair.damage for rated in drawn]
    assert {kind: kinds.count(kind) for kind in kinds} == dict.fromkeys(paragraphs.DAMAGES, 5)
    assert [rated.a for rated in drawn].count("original") == 10
    assert all({rated.a, rated.b} == {"original", "damaged"} for rated in drawn)


def test_the_sheet_holds_the_texts_and_nothing_from_the_key(tmp_path, found):
    assert paragraphs.main(["sheet", "--out", str(tmp_path)]) == 0
    rows = json.loads((tmp_path / "sheet.json").read_text(encoding="utf-8"))
    answer = json.loads((tmp_path / "key.json").read_text(encoding="utf-8"))
    texts = {pair.id: pair for pair in found}
    assert len(rows) == 20 and all(set(row) == {"number", "A", "B"} for row in rows)
    for row, entry in zip(rows, answer, strict=True):
        assert row["A"] == getattr(texts[entry["pair"]], entry["A"])
        assert row["B"] == getattr(texts[entry["pair"]], entry["B"])


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        (
            '{"promise": "x", "delivered": "Yes", "conclusion": "One.", "disconnected": ["Two."]}',
            {
                "promise": "x",
                "delivered": "yes",
                "conclusion": "One.",
                "disconnected": ["Two."],
            },
        ),
        (
            '{"promise": null, "delivered": "no", "conclusion": null, "disconnected": []}',
            {"promise": "", "delivered": "no", "conclusion": "", "disconnected": []},
        ),
        (
            "I cannot tell.",
            {"promise": None, "delivered": None, "conclusion": None, "disconnected": None},
        ),
    ],
)
def test_replies_are_parsed_and_null_is_not_unreadable(reply, expected):
    assert paragraphs.parsed(reply) == expected
    assert paragraphs.readable(expected) == ("cannot" not in reply)


TEXT = "Rain keeps the bees at home. Visits fell by half in our plots. Rain cuts the harvest."


@pytest.mark.parametrize(
    ("changes", "raised"),
    [
        ({}, set()),
        ({"promise": "", "delivered": "no"}, {"promise"}),
        ({"delivered": "no"}, {"promise"}),
        ({"conclusion": ""}, {"conclusion"}),
        ({"conclusion": "The harvest is cut by rain."}, {"conclusion"}),
        ({"conclusion": "rain cuts the harvest"}, set()),
        ({"disconnected": ["Visits fell by half in our plots."]}, {"connection"}),
        ({"disconnected": ["Rain keeps the bees at home."]}, set()),
        ({"disconnected": ["A sentence that is not there."]}, set()),
    ],
)
def test_faults_need_a_quote_that_is_in_the_text(changes, raised):
    faults = paragraphs.faults(answers(TEXT, **changes), TEXT)
    assert {name for name, hit in faults.items() if hit} == raised


def test_a_text_with_one_readable_call_is_undecided_and_counts_as_flagged():
    case = paragraphs.checklist.Case("a", "single", 0, TEXT)
    unread = {"case": case.id, "model": JUDGE, "answers": paragraphs.parsed("")}
    good = {"case": case.id, "model": JUDGE, "answers": answers(TEXT)}
    assert paragraphs.judged([case], [good, unread, unread], JUDGE) == {case.id: None}
    assert paragraphs.flagged(None)
    shares = paragraphs.judged([case], [good, good, unread], JUDGE)[case.id]
    assert set(shares.values()) == {Fraction(0)} and not paragraphs.flagged(shares)


def test_a_check_that_sees_every_damage_and_agrees_with_the_owner_holds(corpus, found):
    choices = {
        rated.number: "A" if rated.a == "original" else "B" for rated in paragraphs.draw(found)
    }
    records = replies(corpus, found, lambda case: case.kind == "damaged")
    result = paragraphs.score(corpus, found, records, choices)
    entry = result["readers"][JUDGE]
    assert result["held"] and entry["pairs"]["won"] == 40 and entry["singles"]["flagged"] == 0
    assert entry["owner"]["agreed"] == entry["owner"]["decided"] == 20
    assert result["longer"]["pairs"]["won"] == 20
    reversed_choices = {number: "B" if side == "A" else "A" for number, side in choices.items()}
    against = paragraphs.score(corpus, found, records, reversed_choices)
    assert against["readers"][JUDGE]["bars"] == {
        "pairs": True,
        "false_alarms": True,
        "owner": False,
    }
    assert not against["held"]


def test_a_silent_check_ties_every_pair_and_fails(corpus, found):
    records = replies(corpus, found, lambda case: False)
    result = paragraphs.score(corpus, found, records, dict.fromkeys(range(1, 21), "A"))
    entry = result["readers"][JUDGE]
    assert entry["pairs"]["won"] == 0 and entry["owner"]["ties"] == 20
    assert not entry["bars"]["pairs"] and not entry["bars"]["owner"]


def test_a_check_that_flags_good_paragraphs_fails(corpus, found):
    records = replies(corpus, found, lambda case: case.kind == "single" and case.index % 2)
    result = paragraphs.score(corpus, found, records, dict.fromkeys(range(1, 21), "A"))
    assert not result["readers"][JUDGE]["bars"]["false_alarms"]
    assert 0 < len(result["to_label"]) <= paragraphs.LISTED


@pytest.mark.parametrize(
    ("decided", "agreed", "held"),
    [(20, 15, True), (20, 14, False), (13, 10, True), (13, 9, False), (12, 12, False)],
)
def test_agreement_needs_three_quarters_of_enough_decided_pairs(decided, agreed, held):
    owner = dict.fromkeys(range(decided), "original")
    leanings = {pair: "original" if pair < agreed else "tie" for pair in owner}
    assert paragraphs.agreement(owner, leanings)["held"] == held


def test_one_damage_missed_by_most_pairs_fails_the_pairs_bar(found):
    missed = [pair.id for pair in found if pair.damage == "merge"][:6]
    leanings = {pair.id: "tie" if pair.id in missed else "original" for pair in found}
    assert not paragraphs.ordered(paragraphs.tally(found, leanings))
    leanings[missed[0]] = "original"
    assert paragraphs.ordered(paragraphs.tally(found, leanings))


@pytest.mark.parametrize("command", [["pilot", "--source", "warm-models"], ["run"]])
def test_no_model_is_called_before_the_owner_has_answered(tmp_path, monkeypatch, command):
    monkeypatch.setattr(paragraphs.ratings, "__defaults__", (tmp_path / "ratings.toml",))
    monkeypatch.setattr(paragraphs.checklist, "collect", lambda *_: pytest.fail("called a model"))
    assert paragraphs.main(command) == 1


def test_ratings_need_every_pair_and_a_known_choice(tmp_path):
    path = tmp_path / "ratings.toml"
    rows = [f'[[rating]]\nnumber = {number}\nchoice = "A"\n' for number in range(1, 21)]
    path.write_text("\n".join(rows))
    assert paragraphs.ratings(path) == dict.fromkeys(range(1, 21), "A")
    path.write_text("\n".join(rows[:-1]))
    with pytest.raises(build.BuildError, match="one answer for each"):
        paragraphs.ratings(path)
    path.write_text("\n".join(rows).replace('"A"', '"C"', 1))
    with pytest.raises(build.BuildError, match="not one of"):
        paragraphs.ratings(path)


@pytest.mark.parametrize("pilot", [None, 5.0])
def test_run_refuses_without_a_pilot_under_budget(tmp_path, monkeypatch, pilot):
    monkeypatch.setattr(paragraphs, "RESULTS", tmp_path)
    monkeypatch.setattr(paragraphs, "ratings", lambda: dict.fromkeys(range(1, 21), "A"))
    monkeypatch.setattr(paragraphs.checklist, "collect", lambda *_: pytest.fail("called a model"))
    if pilot is not None:
        (tmp_path / paragraphs.PILOT).write_text(json.dumps({"projected_usd": pilot}))
    assert paragraphs.main(["run"]) == 1


def test_the_prompt_takes_a_paragraph_and_the_report_renders(corpus, found):
    prompt = paragraphs.PROMPT.format(text=TEXT)
    assert TEXT in prompt and '{"promise": string or null' in prompt
    records = replies(corpus, found, lambda case: case.kind == "damaged")
    scores = paragraphs.score(corpus, found, records, dict.fromkeys(range(1, 21), "A"))
    result = {"commit": "c", "command": "x", "calls": 3, "cost_usd": 1.0, "score": scores}
    text = paragraphs.report(json.loads(json.dumps(result)))
    assert "40/40 (100%), held" in text and "| the longer text | 20/40 (50%)" in text
