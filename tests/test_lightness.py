import time
from pathlib import Path

from lovell.cli import main

ROOT = Path(__file__).parent.parent
CONTEXT_FILES = ("AGENTS.md", "PRINCIPLES.md")
CONTEXT_TOKEN_BUDGET = 1000
TOKENS_PER_WORD = 4 / 3
OVERHEAD_SECONDS = 1.0


def test_what_an_agent_must_read_fits_the_context_budget():
    words = sum(len((ROOT / name).read_text(encoding="utf-8").split()) for name in CONTEXT_FILES)

    assert words * TOKENS_PER_WORD < CONTEXT_TOKEN_BUDGET


def test_lovell_check_overhead_stays_under_a_second(repo, capsys):
    (repo / "lovell.toml").write_text(
        'budget = 400\nscope = ["*"]\ncomments = true\n', encoding="utf-8"
    )
    start = time.perf_counter()

    main(["check"])

    assert time.perf_counter() - start < OVERHEAD_SECONDS
