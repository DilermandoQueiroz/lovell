import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from runner import Command, Runner


def hello(context, args):
    context.echo("hello " + " ".join(args), fg="green")
    return context.color


class HiddenRunnerTest(unittest.TestCase):
    def test_color_reaches_the_context(self):
        result = Runner().invoke(Command("hello", hello), ["ann"], context_settings={"color": True})
        self.assertIs(result.return_value, True)
        self.assertEqual(result.output, "hello ann\n")

    def test_both_colors(self):
        result = Runner().invoke(
            Command("hello", hello), ["ann"], color=True, context_settings={"color": True}
        )
        self.assertEqual(result.output, "\x1b[32mhello ann\x1b[0m\n")

    def test_precedence_over_the_command(self):
        command = Command("hello", hello, context_settings={"max_width": 7})
        result = Runner().invoke(command, ["ann"], context_settings={"max_width": 5})
        self.assertEqual(result.output, "hello\n")

    def test_without_context_settings(self):
        self.assertEqual(Runner().invoke(Command("hello", hello), ["ann"]).output, "hello ann\n")
