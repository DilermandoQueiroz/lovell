from lovell.config import Config
from lovell.diff import Diff
from lovell.init import END, START, render_block
from lovell.report import Finding

AGENTS = "AGENTS.md"


def run(diff: Diff, config: Config) -> list[Finding]:
    path = diff.root / AGENTS
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    start = text.find(START)
    if start == -1:
        return []
    line = text.count("\n", 0, start) + 1
    end = text.find(END, start)
    if end == -1:
        return [Finding("block", f"{START} has no {END}", f"add {END}", AGENTS, line)]
    if text[start + len(START) : end] == f"\n{render_block(config)}":
        return []
    cause = "the lovell block is out of date"
    return [Finding("block", cause, "run uvx lovell init", AGENTS, line)]
