class CycleError(Exception):
    def __init__(self, blocked: list):
        super().__init__("cycle among: " + ", ".join(blocked))
        self.blocked = blocked


def parse_dependencies(text: str) -> list:
    pairs = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        before, _, after = line.partition("->")
        pairs.append((before.strip(), after.strip()))
    return pairs


def plan(priorities: dict, dependencies: list) -> list:
    raise NotImplementedError
