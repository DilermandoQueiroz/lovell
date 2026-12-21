from pathlib import Path

import build
import pytest
import terms_bench

TINY = Path(__file__).parent / "fixtures" / "tiny"


@pytest.fixture(scope="module")
def scored():
    return terms_bench.score(build.build(build.load(TINY)))


def test_planted_cases_add_one_sentence_each():
    text = build.build(build.load(TINY))["reference.tex"]

    expanded = terms_bench.expanded(text)

    assert terms_bench.planted(text).count(terms_bench.USE) == 1
    assert expanded.index(terms_bench.DEFINITION) < expanded.index(terms_bench.USE)


def test_every_case_is_scored(scored):
    assert set(scored) == {*terms_bench.FLAWS, *terms_bench.DECOYS}
    assert scored["acronym"]["caught"]
    assert scored["expanded"]["new"] == [] and scored["verb"]["new"] == []


def test_a_used_acronym_cannot_be_planted():
    with pytest.raises(build.BuildError):
        terms_bench.planted(f"Text with {terms_bench.ACRONYM}.\n")
