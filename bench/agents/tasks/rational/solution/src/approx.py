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
    terms = continued_fraction(x, 64)
    p0, q0, p1, q1 = 0, 1, 1, 0
    candidates = []
    for term in terms:
        p2, q2 = term * p1 + p0, term * q1 + q0
        if q2 > max_denominator:
            step = (max_denominator - q0) // q1
            candidates.append(Fraction(p0 + step * p1, q0 + step * q1))
            break
        p0, q0, p1, q1 = p1, q1, p2, q2
    candidates.append(Fraction(p1, q1))
    return min(candidates, key=lambda candidate: (abs(candidate - x), candidate.denominator))
