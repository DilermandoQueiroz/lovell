import math
from fractions import Fraction


def percentages(shares: list) -> list:
    whole = sum(shares)
    return [Fraction(100 * share, whole) if whole else Fraction(0) for share in shares]


def apportion(weights: list, total: int) -> list:
    exact = [Fraction(weight) for weight in weights]
    if min(exact, default=0) < 0:
        raise ValueError("negative weight")
    if not total:
        return [0 for _ in exact]
    if not sum(exact):
        raise ValueError("nothing to apportion by")
    quotas = [total * weight / sum(exact) for weight in exact]
    shares = [math.floor(quota) for quota in quotas]
    ranked = sorted(
        enumerate(exact), key=lambda item: (shares[item[0]] - quotas[item[0]], -item[1], item[0])
    )
    for position, _ in ranked[: total - sum(shares)]:
        shares[position] += 1
    return shares
