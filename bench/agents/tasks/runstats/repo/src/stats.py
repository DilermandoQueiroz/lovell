class Running:
    def __init__(self):
        self.count = 0
        self.total = 0.0
        self.squares = 0.0

    def push(self, value: float) -> None:
        self.count += 1
        self.total += value
        self.squares += value * value

    def extend(self, values) -> "Running":
        for value in values:
            self.push(value)
        return self

    def mean(self) -> float:
        if self.count == 0:
            raise ValueError("mean of no values")
        return self.total / self.count

    def variance(self) -> float:
        if self.count < 2:
            raise ValueError("variance needs at least two values")
        return (self.squares - self.total * self.total / self.count) / (self.count - 1)

    def merge(self, other: "Running") -> "Running":
        merged = Running()
        merged.count = self.count + other.count
        merged.total = self.total + other.total
        merged.squares = self.squares + other.squares
        return merged
