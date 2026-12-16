import math


def logsumexp(values: list) -> float:
    if not values:
        raise ValueError("logsumexp of no values")
    peak = max(values)
    if math.isinf(peak):
        return peak
    return peak + math.log(sum(math.exp(value - peak) for value in values))


def softmax(values: list) -> list:
    normalizer = logsumexp(values)
    return [math.exp(value - normalizer) for value in values]


def log_softmax(values: list) -> list:
    normalizer = logsumexp(values)
    return [value - normalizer for value in values]


def argmax(values: list) -> int:
    return max(range(len(values)), key=values.__getitem__)
