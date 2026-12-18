from lovell import config
from lovell.config import Config, PinError
from lovell.diff import Diff
from lovell.init import END, START, render_block
from lovell.report import Finding

AGENTS = "AGENTS.md"


def proposed_policy(diff: Diff) -> Config | None:
    path = diff.root / config.FILENAME
    if not path.is_file():
        return None
    try:
        return config.parse(path.read_bytes())
    except PinError:
        raise
    except config.ConfigError:
        return None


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
    try:
        policies = [config, proposed_policy(diff)]
    except PinError:
        return []
    current = {f"\n{render_block(policy)}" for policy in policies if policy is not None}
    if text[start + len(START) : end] in current:
        return []
    cause = "the lovell block is out of date"
    return [Finding("block", cause, "run uvx lovell init", AGENTS, line)]
