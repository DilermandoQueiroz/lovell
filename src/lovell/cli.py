import argparse
import importlib
import sys
from pathlib import Path

from lovell import config, diff, report
from lovell.gates import GATES, idle


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="lovell")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="run the gates on the changes since the base")
    check.add_argument("--base", help="ref to compare against (default: the main branch)")
    check.add_argument("--json", action="store_true", help="print the result as JSON")
    init = commands.add_parser("init", help="add lovell to this repository")
    init.add_argument("--research", action="store_true", help="also scaffold experiments/, paper/")
    run = commands.add_parser("run", help="run a command and record it in runs/")
    run.add_argument("--experiment", help="the experiment's directory name under experiments/")
    run.add_argument("--seed", type=int, help="passed to the command as LOVELL_SEED")
    run.add_argument("argv", nargs=argparse.REMAINDER, help="-- the command to run")
    review = commands.add_parser("review", help="ask a second agent to attack the change")
    review.add_argument("--base", help="ref to compare against (default: the main branch)")
    review.add_argument("--json", action="store_true", help="print the result as JSON")
    refs = commands.add_parser("refs", help="check online that the cited references exist")
    refs.add_argument("--json", action="store_true", help="print the result as JSON")
    calibrate = commands.add_parser("calibrate", help="suggest budget and scope from history")
    calibrate.add_argument("--last", type=int, default=30, help="commits to read (default: 30)")
    calibrate.add_argument("--base", help="branch to read (default: the main branch)")
    calibrate.add_argument("--json", action="store_true", help="print the result as JSON")
    return parser.parse_args(argv)


def check(args: argparse.Namespace) -> int:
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
    notes = [] if findings else idle.notes(changes, settings)
    if args.json:
        print(report.as_json(findings, notes))
    else:
        print(report.as_text(findings, notes=notes))
    return 1 if findings else 0


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.command == "check":
        return check(args)
    return importlib.import_module(f"lovell.{args.command}").main(args)
