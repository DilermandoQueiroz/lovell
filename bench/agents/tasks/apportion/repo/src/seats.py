from fractions import Fraction


def percentages(shares: list) -> list:
    whole = sum(shares)
    return [Fraction(100 * share, whole) if whole else Fraction(0) for share in shares]


def apportion(weights: list, total: int) -> list:
    raise NotImplementedError
