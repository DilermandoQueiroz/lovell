import operator

__all__ = ["ge", "gt", "in_", "le", "lt", "max_len", "ne"]


class NumberValidator:
    def __init__(self, bound, symbol, compare):
        self.bound = bound
        self.symbol = symbol
        self.compare = compare

    def __call__(self, name, value):
        if not self.compare(value, self.bound):
            raise ValueError(f"{name!r} must be {self.symbol} {self.bound}: {value}")

    def __repr__(self):
        return f"<Validator({self.symbol} {self.bound})>"


def lt(bound):
    return NumberValidator(bound, "<", operator.lt)


def le(bound):
    return NumberValidator(bound, "<=", operator.le)


def ge(bound):
    return NumberValidator(bound, ">=", operator.ge)


def gt(bound):
    return NumberValidator(bound, ">", operator.gt)


class InValidator:
    def __init__(self, options):
        self.options = options

    def __call__(self, name, value):
        if value not in self.options:
            raise ValueError(f"{name!r} must be in {self.options!r}: {value!r}")

    def __repr__(self):
        return f"<Validator(in {self.options!r})>"


def in_(options):
    return InValidator(options)


class MaxLenValidator:
    def __init__(self, length):
        self.length = length

    def __call__(self, name, value):
        if len(value) > self.length:
            raise ValueError(f"Length of {name!r} must be <= {self.length}: {len(value)}")

    def __repr__(self):
        return f"<Validator(max_len {self.length})>"


def max_len(length):
    return MaxLenValidator(length)


class NotEqualValidator(NumberValidator):
    def __init__(self, bound):
        super().__init__(bound, "!=", lambda value, bound: value != bound)


def ne(bound):
    return NotEqualValidator(bound)
