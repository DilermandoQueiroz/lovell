import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from runner import Command, Runner


def hello(context, args):
    context.echo("hello " + " ".join(args), fg="green")
    return context.color


class RunnerTest(unittest.TestCase):
    def test_output_and_return_value(self):
        result = Runner().invoke(Command("hello", hello), ["ann"])
        self.assertEqual(result.output, "hello ann\n")
        self.assertIs(result.return_value, False)

    def test_extra_settings(self):
        result = Runner().invoke(Command("hello", hello), ["ann"], max_width=5)
        self.assertEqual(result.output, "hello\n")

    def test_command_settings(self):
        command = Command("hello", hello, context_settings={"max_width": 7})
        self.assertEqual(Runner().invoke(command, ["ann"]).output, "hello a\n")
