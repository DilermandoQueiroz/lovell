import re
import shutil
import tomllib
from pathlib import Path

import build
import pytest

TINY = Path(__file__).parent / "fixtures" / "tiny"


@pytest.fixture(scope="module")
def reference():
    return build.load(TINY)


@pytest.fixture(scope="module")
def files(reference):
    return build.build(reference, seed=0)


def prose(text):
    return [
        sentence
        for block in build.parse(text)
        if block.kind == "paragraph"
        for sentence in build.sentences(block.text)
    ]


def paragraphs(text):
    return [block.text for block in build.parse(text) if block.kind == "paragraph"]


def manifest(files):
    return {entry["id"]: entry for entry in tomllib.loads(files["manifest.toml"])["variant"]}


def body_rows(text):
    match, table = build.tabular(next(b for b in build.parse(text) if b.kind == "table"))
    return [table[index].cells for index in build.data(table)]


def copy(tmp_path, **changes):
    target = tmp_path / "tiny"
    shutil.copytree(TINY, target)
    for name, change in changes.items():
        path = target / f"{name}.{'tex' if name == 'original' else 'toml'}"
        path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")
    return target


def test_sentences_keep_math_decimals_and_abbreviations_whole():
    text = "We set $x = 1. Y$ here. Accuracy is 97.3 on i.e. ELMo, e.g. Fig. 2 shows. Next one."
    assert build.sentences(text) == [
        "We set $x = 1. Y$ here.",
        "Accuracy is 97.3 on i.e. ELMo, e.g. Fig. 2 shows.",
        "Next one.",
    ]


def test_renames_apply_longest_key_first_and_whole_words_only():
    reference = build.Reference(
        id="r",
        original="",
        terms=[],
        key=[],
        renames={"Wan": "Ost", "Wan-Move": "Ost-Glide", "Wan-Move-14B-480P": "Ost-Glide-L"},
    )
    change = build.disguiser(reference)
    text = "Wan-Move-14B-480P beats Wan-Move, which extends Wan; Wanda stays."
    assert change(text) == "Ost-Glide-L beats Ost-Glide, which extends Ost; Wanda stays."


def test_disguise_renames_text_terms_and_key_together_and_keeps_numbers(files):
    text = files["reference.tex"]
    terms = tomllib.loads(files["terms.toml"])["term"]
    key = tomllib.loads(files["key.toml"])["question"]
    everything = text + files["terms.toml"] + files["key.toml"]
    for old in ("ELMo", "Penn Treebank", "MLP-2"):
        assert old not in everything
    assert "Tarnet layer 1 & 1024 & 97.3 & 73.8" in text
    assert "$\\eta = 0.5$" in text and "1,000 steps" in text and "12.5\\% more" in text
    assert "Tarnet" in terms[2]["definition"]
    answers = {question["id"]: question.get("answer") for question in key}
    numbers = {question["id"]: question.get("number") for question in key}
    assert answers["q3"] == ["Tarnet"] and answers["q4"] == ["Halden Treebank"]
    assert answers["q5"] == ["Vexa-2"]
    assert numbers["q6"] == "97.3" and numbers["q9"] == "5.0" and numbers["q10"] == "12.5\\%"
    for number in numbers.values():
        assert number is None or number in text
    assert "Vexa-2" in key[8]["text"] and "Tarnet" in key[8]["text"]


def test_every_manifest_quote_occurs_in_its_variant(files):
    entries = manifest(files)
    assert list(entries) == ["D1", "D2", "D3", "D4", "D5", "D6", "K1", "K2", "K3"]
    for name, entry in entries.items():
        assert bool(entry["quotes"]) == (entry["kind"] == "degradation"), name
        for quote in entry["quotes"]:
            assert quote in files[f"{name}.tex"], (name, quote)


def test_name_drift_keeps_the_first_use_and_alternates_the_rest(files):
    found = re.findall(r"selectivity|specificity|probe gap", files["D1.tex"], re.IGNORECASE)
    assert found == [
        "selectivity",
        "specificity",
        "selectivity",
        "probe gap",
        "specificity",
        "Selectivity",
    ]


def test_late_definition_moves_after_the_third_use(files):
    definition = "The selectivity of a probe is its accuracy on the real task"
    sentences = prose(files["D2.tex"])
    users = [i for i, s in enumerate(sentences) if "selectivity" in s.lower()]
    moved = next(i for i, s in enumerate(sentences) if s.startswith(definition))
    assert moved == users[2]
    assert sentences[moved - 1].startswith("Its selectivity on that layer is 23.5")
    assert sorted(sentences) == sorted(prose(files["reference.tex"]))


def test_internal_names_replace_both_terms_and_drop_their_first_sentences(files):
    text = files["D3.tex"]
    assert not re.search("control task|linear probe", text, re.IGNORECASE)
    assert "run A" in text and "cfg-B" in text
    assert "A linear probe is a logistic" not in text
    assert "A control task gives every word type" not in text
    assert len(prose(text)) == len(prose(files["reference.tex"])) - 2


def test_buried_lead_moves_five_first_sentences_to_the_end(files):
    moved = manifest(files)["D4"]["quotes"]
    assert len(moved) == 5
    before, after = paragraphs(files["reference.tex"]), paragraphs(files["D4.tex"])
    changed = [(old, new) for old, new in zip(before, after, strict=True) if old != new]
    assert len(changed) == 5
    for (old, new), first in zip(changed, moved, strict=True):
        assert build.sentences(old)[0] == first == build.sentences(new)[-1]
        assert build.sentences(new)[:-1] == build.sentences(old)[1:]


def test_number_dump_keeps_two_columns_and_states_the_rest_after_the_table(files):
    assert all(len(cells) == 2 for cells in body_rows(files["D5.tex"]))
    assert "\\begin{tabular}{lc}" in files["D5.tex"]
    blocks = build.parse(files["D5.tex"])
    table = next(i for i, block in enumerate(blocks) if block.kind == "table")
    dumped = blocks[table + 1].text
    assert dumped == manifest(files)["D5"]["quotes"][0]
    assert dumped.startswith("For Tarnet layer 0, Accuracy is 93.1; for Tarnet layer 0, Control")
    for value in ("93.1", "75.4", "97.3", "73.8", "96.1", "70.2"):
        assert value in dumped


def test_merged_topics_joins_three_pairs_from_different_sections(files):
    blocks = build.parse(files["reference.tex"])
    section = dict(zip((block.text for block in blocks), build.sections(blocks), strict=True))
    before, after = paragraphs(files["reference.tex"]), paragraphs(files["D6.tex"])
    quotes = manifest(files)["D6"]["quotes"]
    assert len(quotes) == 3 and len(after) == len(before) - 3
    expected = list(before)
    for quote in quotes:
        first, second = next(
            (a, b) for a in before for b in before if a != b and f"{a} {b}" == quote
        )
        assert before.index(first) < before.index(second)
        assert section[first] != section[second]
        assert min(len(build.sentences(first)), len(build.sentences(second))) >= 3
        expected[expected.index(first)] = quote
        expected.remove(second)
    assert after == expected


def test_subsections_share_the_section_that_holds_them():
    text = "Zero.\n\n\\section{A}\n\nOne.\n\n\\subsection{B}\n\nTwo.\n\n\\section{C}\n\nThree."
    assert build.sections(build.parse(text)) == [0, 1, 1, 1, 1, 2, 2]


def test_merged_topics_needs_pairs_across_sections():
    blocks = build.parse("\\section{A}\n\n" + "\n\n".join(["One. Two. Three."] * 9))
    with pytest.raises(build.BuildError, match="too few paragraphs"):
        build.merged(blocks, build.Context([], 0, set()))


def test_split_decoy_only_breaks_the_longest_paragraph(files):
    before, after = paragraphs(files["reference.tex"]), paragraphs(files["K1.tex"])
    assert prose(files["K1.tex"]) == prose(files["reference.tex"])
    assert len(after) == len(before) + 1
    longest = max(before, key=len)
    index = before.index(longest)
    assert after[index] + " " + after[index + 1] == longest


def test_synonym_decoy_swaps_ten_words_and_nothing_else(files, reference):
    before, after = prose(files["reference.tex"]), prose(files["K2.tex"])
    assert len(before) == len(after)
    swapped = set()
    for old, new in zip(before, after, strict=True):
        old_words, new_words = old.split(), new.split()
        assert len(old_words) == len(new_words)
        for a, b in zip(old_words, new_words, strict=True):
            if a != b:
                bare = re.sub(r"\W", "", a).lower()
                assert build.SYNONYMS[bare] == re.sub(r"\W", "", b).lower()
                swapped.add(bare)
    assert len(swapped) == 10
    names = " ".join(term["name"] for term in reference.terms).lower()
    assert not any(word in names for word in swapped)
    assert files["K2.tex"].count("\\begin{tabular}") == 1
    assert body_rows(files["K2.tex"]) == body_rows(files["reference.tex"])


def test_reorder_decoy_reverses_body_rows_under_the_same_header(files):
    before, after = body_rows(files["reference.tex"]), body_rows(files["K3.tex"])
    assert after == [before[0], *reversed(before[1:])]
    assert prose(files["K3.tex"]) == prose(files["reference.tex"])


def test_same_seed_gives_identical_output_and_only_d4_and_d6_read_the_seed(reference, files):
    assert build.build(reference, seed=0) == files
    other = build.build(reference, seed=3)
    differing = {name for name in files if files[name] != other[name]}
    assert differing <= {"D4.tex", "D6.tex", "manifest.toml"}


def test_a_reference_without_a_table_names_itself_and_the_degradation(tmp_path):
    target = copy(
        tmp_path,
        original=lambda text: re.sub(r"\\begin\{table\}.*?\\end\{table\}", "", text, flags=re.S),
    )
    with pytest.raises(build.BuildError, match=r"^tiny: D5: no table has at least 3 columns"):
        build.build(build.load(target))


def test_a_key_term_used_too_rarely_is_an_error(tmp_path):
    target = copy(tmp_path, original=lambda text: text.replace("selectivity", "score"))
    with pytest.raises(build.BuildError, match=r"^tiny: D1: key term 'selectivity' occurs"):
        build.build(build.load(target))


def test_a_key_number_found_only_inside_a_longer_number_is_an_error(tmp_path):
    target = copy(tmp_path, key=lambda text: text.replace('number = "97.3"', 'number = "97"'))
    with pytest.raises(build.BuildError, match=r"^tiny: key number '97' does not occur"):
        build.load(target)


def test_main_writes_every_file_under_the_reference_id(tmp_path):
    corpus = tmp_path / "corpus"
    shutil.copytree(TINY, corpus / "tiny")
    assert build.main(["--corpus", str(corpus), "--out", str(tmp_path / "out")]) == 0
    written = {path.name for path in (tmp_path / "out" / "tiny").iterdir()}
    assert written == {"reference.tex", "terms.toml", "key.toml", "manifest.toml"} | {
        f"{name}.tex" for name in build.VARIANTS
    }


@pytest.mark.parametrize("directory", build.discover(), ids=lambda path: path.name)
def test_each_corpus_reference_builds(directory):
    build.build(build.load(directory))
