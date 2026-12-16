import re

TOKEN = re.compile(r"\s*(?:(\()|(\))|([!&|])|(\S+))")


class QueryError(ValueError):
    pass


def has_error(flow):
    return flow.get("error") is not None


def has_response(flow):
    return flow.get("response") is not None


def is_request_only(flow):
    return flow.get("response") is None


def method_is(value):
    return lambda flow: flow.get("method", "").upper() == value.upper()


def url_contains(value):
    return lambda flow: value in flow.get("url", "")


UNARY = {"~e": has_error, "~s": has_response, "~q": is_request_only}
WITH_VALUE = {"~m": method_is, "~u": url_contains}


def tokenize(text: str) -> list:
    tokens = []
    position = 0
    text = text.replace("(", " ( ").replace(")", " ) ").rstrip()
    while position < len(text):
        match = TOKEN.match(text, position)
        if match is None:
            raise QueryError(f"cannot read {text[position:]!r}")
        tokens.append(next(group for group in match.groups() if group is not None))
        position = match.end()
    return tokens


class Parser:
    def __init__(self, tokens: list):
        self.tokens = tokens
        self.position = 0

    def peek(self):
        return self.tokens[self.position] if self.position < len(self.tokens) else None

    def take(self):
        token = self.peek()
        if token is None:
            raise QueryError("unexpected end of query")
        self.position += 1
        return token

    def expression(self):
        left = self.term()
        while self.peek() == "|":
            self.take()
            right = self.term()
            left = (lambda a, b: lambda flow: a(flow) or b(flow))(left, right)
        return left

    def term(self):
        left = self.factor()
        while self.peek() == "&":
            self.take()
            right = self.factor()
            left = (lambda a, b: lambda flow: a(flow) and b(flow))(left, right)
        return left

    def factor(self):
        token = self.take()
        if token == "!":
            inner = self.factor()
            return lambda flow: not inner(flow)
        if token == "(":
            inner = self.expression()
            if self.take() != ")":
                raise QueryError("missing closing bracket")
            return inner
        if token in UNARY:
            return UNARY[token]
        if token in WITH_VALUE:
            return WITH_VALUE[token](self.take())
        raise QueryError(f"unknown filter {token!r}")


def compile_query(text: str):
    parser = Parser(tokenize(text))
    query = parser.expression()
    if parser.peek() is not None:
        raise QueryError(f"unexpected {parser.peek()!r}")
    return query
