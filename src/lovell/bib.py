import re
from dataclasses import dataclass
from typing import NoReturn

SKIPPED = {"comment", "string", "preamble"}
KIND = re.compile(r"[A-Za-z]+")
KEY = re.compile(r"[^\s,{}()\"#%'=\\]+")
NAME = re.compile(r"[A-Za-z0-9_:.+/-]+")


@dataclass(frozen=True)
class Entry:
    key: str
    kind: str
    fields: dict[str, str]
    line: int


class Reader:
    def __init__(self, text: str) -> None:
        self.text = text
        self.position = 0

    def line(self, position: int) -> int:
        return self.text.count("\n", 0, position) + 1

    def fail(self, message: str) -> NoReturn:
        raise ValueError(f"line {self.line(self.position)}: {message}")

    def at(self, char: str) -> bool:
        while self.position < len(self.text) and self.text[self.position].isspace():
            self.position += 1
        return self.text.startswith(char, self.position)

    def expect(self, char: str) -> None:
        if not self.at(char):
            self.fail(f"expected '{char}'")
        self.position += 1

    def token(self, pattern: re.Pattern[str], what: str) -> str:
        self.at("")
        match = pattern.match(self.text, self.position)
        if match is None:
            self.fail(f"expected {what}")
        self.position = match.end()
        return match.group()

    def delimited(self, closing: str) -> str:
        start = self.position + 1
        depth = 0
        for index in range(start, len(self.text)):
            char = self.text[index]
            if char == closing and depth == 0:
                self.position = index + 1
                return self.text[start:index]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
        self.fail("unterminated value")

    def value(self) -> str:
        if self.at("{"):
            return self.delimited("}")
        if self.at('"'):
            return self.delimited('"')
        return self.token(NAME, "a field value")

    def closes(self) -> bool:
        if self.at("}"):
            self.position += 1
            return True
        return False

    def entry(self, kind: str, line: int) -> Entry:
        key = self.token(KEY, "a citation key")
        fields = {}
        while not self.closes():
            self.expect(",")
            if self.closes():
                break
            name = self.token(NAME, "a field name").lower()
            self.expect("=")
            fields[name] = self.value()
        return Entry(key, kind, fields, line)


def parse(text: str) -> dict[str, Entry]:
    reader = Reader(text)
    entries = {}
    while (start := text.find("@", reader.position)) != -1:
        reader.position = start + 1
        kind = reader.token(KIND, "an entry type").lower()
        if not reader.at("{"):
            reader.fail("expected '{'")
        if kind in SKIPPED:
            reader.delimited("}")
            continue
        reader.position += 1
        entry = reader.entry(kind, reader.line(start))
        if entry.key in entries:
            raise ValueError(f"line {entry.line}: duplicate key '{entry.key}'")
        entries[entry.key] = entry
    return entries
