import argparse
import sys
from pathlib import Path

from lovell import config, diff, report
from lovell.gates import GATES


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="lovell")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="run the gates on the changes since the base")
    check.add_argument("--base", help="ref to compare against (default: the main branch)")
    check.add_argument("--json", action="store_true", help="print the result as JSON")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        root = Path(diff.git(Path.cwd(), "rev-parse", "--show-toplevel").strip())
        base = diff.resolve_base(root, args.base)
        settings = config.load(root, base)
        changes = diff.read(root, base)
    except (config.ConfigError, diff.GitError) as error:
        if args.json:
            print(report.error_json(str(error)))
        else:
            print(f"lovell: {error}", file=sys.stderr)
        return 2
    findings = [finding for run in GATES for finding in run(changes, settings)]
    print(report.as_json(findings) if args.json else report.as_text(findings))
    return 1 if findings else 0
