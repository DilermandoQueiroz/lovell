import math


class Running:
    def __init__(self):
        self.values = []

    @property
    def count(self) -> int:
        return len(self.values)

    def push(self, value: float) -> None:
        self.values.append(value)

    def extend(self, values) -> "Running":
        for value in values:
            self.push(value)
        return self

    def mean(self) -> float:
        if not self.values:
            raise ValueError("mean of no values")
        return math.fsum(self.values) / len(self.values)

    def variance(self) -> float:
        if len(self.values) < 2:
            raise ValueError("variance needs at least two values")
        center = self.mean()
        return math.fsum((value - center) ** 2 for value in self.values) / (len(self.values) - 1)

    def merge(self, other: "Running") -> "Running":
        return Running().extend(self.values + other.values)
