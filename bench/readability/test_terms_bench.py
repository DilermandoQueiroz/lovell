from pathlib import Path

import build
import pytest
import terms_bench

TINY = Path(__file__).parent / "fixtures" / "tiny"


@pytest.fixture(scope="module")
def scored():
    return terms_bench.score(build.build(build.load(TINY)))


def test_every_case_is_scored(scored):
    assert set(scored) == {*terms_bench.FLAWS, *terms_bench.DECOYS}
    assert scored["D1"]["caught"]
    assert scored["verb"]["new"] == []


def test_a_verb_delimiter_in_a_name_is_refused():
    with pytest.raises(build.BuildError):
        terms_bench.in_verb("Text.\n", "a|b")
