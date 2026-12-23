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


@pytest.fixture(scope="module")
def people():
    text = "Rain keeps the bees at home. Visits fell by half in plot {}. Rain cuts the harvest."
    return [
        paragraphs.Revisions(i, text.format(i), text.format(f"{i} too"), "AB"[i % 2])
        for i in range(60)
    ]


def answers(text, **changes):
    return {**CLEAN, "conclusion": build.sentences(text)[-1], **changes}


def replies(corpus, found, bad, people=()):
    everything = [*paragraphs.cases(corpus, found), *paragraphs.versions(list(people))]
    return [
        {
            "case": case.id,
            "model": model,
            "answers": answers(case.text, **({"conclusion": ""} if bad(case) else {})),
        }
        for case in everything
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


def test_a_check_that_sees_every_damage_holds_whatever_people_chose(corpus, found, people):
    choices = {
        rated.number: "A" if rated.a == "original" else "B" for rated in paragraphs.draw(found)
    }
    chosen = {pair.id: pair.chosen for pair in people}

    def bad(case):
        return case.kind == "damaged" or (
            case.reference == "parareval" and case.kind != chosen[case.index]
        )

    records = replies(corpus, found, bad, people)
    result = paragraphs.score(corpus, found, records, choices, people)
    entry = result["readers"][JUDGE]
    assert result["held"] and entry["pairs"]["won"] == 40 and entry["singles"]["flagged"] == 0
    assert entry["owner"]["agreed"] == entry["owner"]["decided"] == 20
    assert result["parareval"]["agreed"] == result["parareval"]["decided"] == 60
    assert result["longer"]["pairs"]["won"] == 20
    reversed_choices = {number: "B" if side == "A" else "A" for number, side in choices.items()}
    assert paragraphs.score(corpus, found, records, reversed_choices, people)["held"]
    others = [paragraphs.Revisions(p.id, p.a, p.b, "B" if p.chosen == "A" else "A") for p in people]
    against = paragraphs.score(corpus, found, records, choices, others)
    assert against["parareval"]["agreed"] == 0
    assert against["readers"][JUDGE]["bars"] == {"pairs": True, "false_alarms": True}
    assert against["held"]


def test_ties_are_counted_apart_from_agreement():
    chosen = dict.fromkeys(range(4), "A")
    row = paragraphs.agreement(chosen, {0: "A", 1: "B", 2: "tie", 3: "A"})
    assert row == {"agreed": 2, "decided": 3, "ties": 1, "pairs": 4}


def test_a_silent_check_ties_every_pair_and_fails(corpus, found, people):
    records = replies(corpus, found, lambda case: False, people)
    result = paragraphs.score(corpus, found, records, dict.fromkeys(range(1, 21), "A"), people)
    entry = result["readers"][JUDGE]
    assert entry["pairs"]["won"] == 0 and entry["owner"]["ties"] == 20
    assert result["parareval"]["ties"] == 60 and result["parareval"]["decided"] == 0
    assert not entry["bars"]["pairs"] and not result["held"]


def test_a_check_that_flags_good_paragraphs_fails(corpus, found, people):
    records = replies(corpus, found, lambda case: case.kind == "single" and case.index % 2, people)
    result = paragraphs.score(corpus, found, records, dict.fromkeys(range(1, 21), "A"), people)
    assert not result["readers"][JUDGE]["bars"]["false_alarms"]
    assert 0 < len(result["to_label"]) <= paragraphs.LISTED


def test_the_owner_answered_nine_pairs_and_chose_the_original_in_five_of_eight(found):
    choices = paragraphs.ratings()
    assert [choices[number] for number in range(1, 10)] == list("BBABA") + ["either"] + list("ABB")
    assert all(choices[number] == "none" for number in range(10, 21))
    owner = paragraphs.preferred(paragraphs.draw(found), choices)
    assert len(owner) == 8 and list(owner.values()).count("original") == 5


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
    monkeypatch.setattr(paragraphs, "dataset", lambda: [])
    monkeypatch.setattr(paragraphs, "revisions", lambda rows: [])
    monkeypatch.setattr(paragraphs.checklist, "collect", lambda *_: pytest.fail("called a model"))
    if pilot is not None:
        (tmp_path / paragraphs.PILOT).write_text(json.dumps({"projected_usd": pilot}))
    assert paragraphs.main(["run"]) == 1


def row(number, paragraph="p", **changes):
    text = "One is here. Two is here. Three is here."
    answers = {"relatedness_A": "Yes strictly", "relatedness_B": "Yes strictly"}
    return {
        "id_pairing": number,
        "id_paragraph": paragraph,
        "model_A_paragraph": changes.pop("a", text),
        "model_B_paragraph": text,
        "eval_annotation": {**answers, paragraphs.ASKED: "A", **changes},
    }


@pytest.mark.parametrize(
    ("changes", "kept"),
    [
        ({}, True),
        ({paragraphs.ASKED: "Both"}, False),
        ({"relatedness_B": "No"}, False),
        ({"relatedness_B": "Yes with additional modifications"}, True),
        ({"a": "One is here. Two is here."}, False),
        ({"a": "One is here. Two is $x$. Three is here."}, False),
    ],
)
def test_only_comparable_revisions_that_followed_the_instruction_are_used(changes, kept):
    assert paragraphs.usable(row(1, **changes)) == kept


def test_the_seed_draws_one_pair_per_paragraph_in_any_order_of_rows():
    rows = [row(number, f"p{number // 3}") for number in range(30)]
    drawn = paragraphs.selected(rows)
    assert sorted(number // 3 for number in drawn) == list(range(10))
    assert drawn == paragraphs.selected(rows[::-1])


def test_eighty_pairs_are_committed_and_match_the_draw_when_the_dataset_is_here():
    ids = tomllib.loads(paragraphs.PARAREVAL.read_text(encoding="utf-8"))["pairs"]
    assert len(set(ids)) == len(ids) == 80
    if paragraphs.CACHE.exists():
        assert [pair.id for pair in paragraphs.revisions(paragraphs.dataset())] == ids


def test_a_missing_or_changed_dataset_stops_the_run(tmp_path, monkeypatch):
    monkeypatch.setattr(paragraphs, "CACHE", tmp_path)
    monkeypatch.setattr(paragraphs.checklist, "collect", lambda *_: pytest.fail("called a model"))
    with pytest.raises(build.BuildError, match="fetch"):
        paragraphs.dataset()
    (tmp_path / "parareval.jsonl").write_text("{}")
    with pytest.raises(build.BuildError, match="checksum"):
        paragraphs.dataset()
    assert paragraphs.main(["pilot", "--source", "warm-models"]) == 1


def test_what_is_kept_of_a_parareval_reply_holds_no_text():
    record = {"case": "parareval/A/1", "reply": TEXT, "cost_usd": 0.1, "answers": answers(TEXT)}
    kept = paragraphs.textless(record, TEXT)
    assert set(kept) == {"case", "cost_usd", "faults"} and "Rain" not in json.dumps(kept)
    assert paragraphs.textless({**record, "answers": paragraphs.parsed("")}, TEXT)["faults"] is None


def test_the_projection_covers_both_models_on_articles_and_the_judge_on_parareval(people):
    records = [
        {"case": case, "model": model, "cost_usd": cost, "answers": answers(TEXT)}
        for case, model, cost in (
            ("warm-models/single/1", JUDGE, 0.001),
            ("warm-models/single/1", OTHER, 0.01),
            ("parareval/A/1", JUDGE, 0.001),
        )
    ]
    found = paragraphs.projection(records, 140, people)
    assert found["full_calls"] == 3 * (140 + 140 + 120)
    assert found["projected_usd"] == pytest.approx(3 * (260 * 0.001 + 140 * 0.01))


@pytest.fixture
def paid(tmp_path, monkeypatch):
    asked = []

    def ask(prompt, model):
        asked.append(model)
        reply = {**CLEAN, "conclusion": "Rain cuts the harvest."}
        return {"reply": json.dumps(reply), "cost_usd": 0.01, "error": None}

    monkeypatch.setattr(paragraphs, "RAW", tmp_path / "raw")
    monkeypatch.setattr(paragraphs, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(paragraphs.quiz, "ask", ask)
    return asked


def test_the_judge_reads_the_articles_first_and_the_other_model_last(paid, people):
    alone = [paragraphs.checklist.Case("a", "single", n, f"{TEXT} {n}") for n in range(4)]
    means = {JUDGE: 0.01, OTHER: 0.01}
    records = paragraphs.gather(alone, people[:2], "c", means)
    assert paid == [JUDGE] * (12 + 12) + [OTHER] * 12
    assert len(records) == 36 and paragraphs.spent() == pytest.approx(0.36)
    assert len(paragraphs.gather(alone, people[:2], "c", means)) == 36 and len(paid) == 36


def test_the_run_stops_before_a_step_that_would_reach_the_budget(paid, people, monkeypatch):
    monkeypatch.setattr(paragraphs, "BUDGET", 0.3)
    alone = [paragraphs.checklist.Case("a", "single", n, f"{TEXT} {n}") for n in range(4)]
    with pytest.raises(build.BuildError, match="stopped at"):
        paragraphs.gather(alone, people[:2], "c", {JUDGE: 0.01, OTHER: 0.01})
    assert paragraphs.spent() < 0.3 and paid == [JUDGE] * 24 + [OTHER] * 4


def test_the_prompt_takes_a_paragraph_and_the_report_renders(corpus, found, people):
    prompt = paragraphs.PROMPT.format(text=TEXT)
    assert TEXT in prompt and '{"promise": string or null' in prompt
    records = replies(corpus, found, lambda case: case.kind == "damaged", people)
    scores = paragraphs.score(corpus, found, records, paragraphs.ratings(), people)
    result = {"commit": "c", "command": "x", "calls": 3, "cost_usd": 1.0, "score": scores}
    text = paragraphs.report(json.loads(json.dumps(result)))
    assert "40/40 (100%), held" in text and "| the longer text | 20/40 (50%)" in text
    assert "**not refuted, not confirmed by people**" in text and "11 unanswered" in text
    assert "**refuted**" in paragraphs.report({**result, "score": {**scores, "held": False}})
