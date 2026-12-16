class Running:
    def __init__(self):
        self.count = 0
        self.average = 0.0
        self.spread = 0.0

    def push(self, value: float) -> None:
        self.count += 1
        delta = value - self.average
        self.average += delta / self.count
        self.spread += delta * (value - self.average)

    def extend(self, values) -> "Running":
        for value in values:
            self.push(value)
        return self

    def mean(self) -> float:
        if self.count == 0:
            raise ValueError("mean of no values")
        return self.average

    def variance(self) -> float:
        if self.count < 2:
            raise ValueError("variance needs at least two values")
        return self.spread / (self.count - 1)

    def merge(self, other: "Running") -> "Running":
        merged = Running()
        merged.count = self.count + other.count
        if merged.count == 0:
            return merged
        delta = other.average - self.average
        merged.average = self.average + delta * other.count / merged.count
        merged.spread = (
            self.spread + other.spread + delta * delta * self.count * other.count / merged.count
        )
        return merged
