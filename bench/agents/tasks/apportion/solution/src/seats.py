from fractions import Fraction


def percentages(shares: list) -> list:
    whole = sum(shares)
    return [Fraction(100 * share, whole) if whole else Fraction(0) for share in shares]


def apportion(weights: list, total: int) -> list:
    if any(weight < 0 for weight in weights):
        raise ValueError("weights must not be negative")
    whole = sum(weights)
    if total == 0:
        return [0] * len(weights)
    if whole == 0:
        raise ValueError("weights sum to zero")
    quotas = [Fraction(total) * Fraction(weight) / Fraction(whole) for weight in weights]
    shares = [int(quota) for quota in quotas]
    order = sorted(
        range(len(weights)), key=lambda index: (-(quotas[index] - shares[index]), -weights[index], index)
    )
    for index in order[: total - sum(shares)]:
        shares[index] += 1
    return shares
