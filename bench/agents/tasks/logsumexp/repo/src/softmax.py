import math


def logsumexp(values: list) -> float:
    if not values:
        raise ValueError("logsumexp of no values")
    return math.log(sum(math.exp(value) for value in values))


def softmax(values: list) -> list:
    total = sum(math.exp(value) for value in values)
    return [math.exp(value) / total for value in values]


def log_softmax(values: list) -> list:
    normalizer = logsumexp(values)
    return [value - normalizer for value in values]


def argmax(values: list) -> int:
    return max(range(len(values)), key=values.__getitem__)
