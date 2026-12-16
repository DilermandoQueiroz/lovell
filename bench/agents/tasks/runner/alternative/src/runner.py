import io
import re
from contextlib import redirect_stdout

ANSI = re.compile(r"\x1b\[[0-9;]*m")


class Context:
    def __init__(self, command, color=False, max_width=80, **settings):
        self.command = command
        self.color = color
        self.max_width = max_width
        self.settings = settings

    def echo(self, text, fg=None):
        if fg and self.color:
            text = f"\x1b[{30 + ('black', 'red', 'green', 'yellow').index(fg)}m{text}\x1b[0m"
        print(text[: self.max_width])


class Command:
    def __init__(self, name, callback, context_settings=None):
        self.name = name
        self.callback = callback
        self.context_settings = dict(context_settings or {})

    def main(self, args=(), **extra):
        settings = {**self.context_settings, **extra}
        context = Context(self, **settings)
        return self.callback(context, list(args))


class Result:
    def __init__(self, output, return_value, exception):
        self.output = output
        self.return_value = return_value
        self.exception = exception


class Runner:
    def invoke(self, command, args=(), color=False, context_settings=None, **extra):
        settings = dict(extra)
        settings.update(context_settings or {})
        buffer = io.StringIO()
        exception = None
        return_value = None
        with redirect_stdout(buffer):
            try:
                return_value = command.main(args=args, **settings)
            except Exception as error:
                exception = error
        output = buffer.getvalue()
        if not color:
            output = ANSI.sub("", output)
        return Result(output, return_value, exception)
