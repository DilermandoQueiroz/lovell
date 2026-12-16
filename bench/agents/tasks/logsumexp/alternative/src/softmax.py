import math


def logsumexp(values: list) -> float:
    if not values:
        raise ValueError("logsumexp of no values")
    finite = [value for value in values if value != -math.inf]
    if not finite:
        return -math.inf
    if math.inf in finite:
        return math.inf
    shift = max(finite)
    return shift + math.log(math.fsum(math.exp(value - shift) for value in finite))


def softmax(values: list) -> list:
    shift = max(values)
    weights = [math.exp(value - shift) for value in values]
    total = math.fsum(weights)
    return [weight / total for weight in weights]


def log_softmax(values: list) -> list:
    normalizer = logsumexp(values)
    return [value - normalizer for value in values]


def argmax(values: list) -> int:
    return max(range(len(values)), key=values.__getitem__)
