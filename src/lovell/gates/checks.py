import subprocess

from lovell.config import Config
from lovell.diff import Diff
from lovell.report import Finding

TAIL_LINES = 30


def run(diff: Diff, config: Config) -> list[Finding]:
    if not config.check:
        return []
    result = subprocess.run(
        config.check,
        shell=True,
        cwd=diff.root,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    if result.returncode == 0:
        return []
    tail = "\n".join(result.stdout.splitlines()[-TAIL_LINES:])
    return [
        Finding(
            gate="checks",
            cause=f"`{config.check}` exited {result.returncode}",
            fix="fix the failures below, then run lovell check again",
            detail=tail,
        )
    ]
