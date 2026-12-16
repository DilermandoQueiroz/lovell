import math
from fractions import Fraction


def continued_fraction(x, terms: int = 20) -> list:
    x = Fraction(x)
    result = []
    for _ in range(terms):
        whole = math.floor(x)
        result.append(whole)
        rest = x - whole
        if rest == 0:
            break
        x = 1 / rest
    return result


def convergents(terms: list) -> list:
    numerators, denominators = [1, terms[0]], [0, 1]
    found = [Fraction(terms[0])]
    for term in terms[1:]:
        numerators.append(term * numerators[-1] + numerators[-2])
        denominators.append(term * denominators[-1] + denominators[-2])
        found.append(Fraction(numerators[-1], denominators[-1]))
    return found


def approximate(x, max_denominator: int) -> Fraction:
    if max_denominator < 1:
        raise ValueError("max_denominator must be at least 1")
    x = Fraction(x)
    closest = x.limit_denominator(max_denominator)
    candidates = {closest}
    for denominator in range(1, max_denominator + 1):
        for numerator in (math.floor(x * denominator), math.ceil(x * denominator)):
            candidate = Fraction(numerator, denominator)
            if abs(candidate - x) <= abs(closest - x):
                candidates.add(candidate)
    return min(candidates, key=lambda candidate: (abs(candidate - x), candidate.denominator))
