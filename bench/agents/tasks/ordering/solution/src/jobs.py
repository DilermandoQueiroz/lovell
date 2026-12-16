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
    waiting = {job: set() for job in priorities}
    for before, after in dependencies:
        if before not in priorities or after not in priorities:
            raise ValueError(f"unknown job in {(before, after)!r}")
        waiting[after].add(before)
    order = []
    while waiting:
        ready = [job for job, needs in waiting.items() if not needs]
        if not ready:
            raise CycleError(sorted(waiting))
        job = min(ready, key=lambda name: (priorities[name], name))
        order.append(job)
        del waiting[job]
        for needs in waiting.values():
            needs.discard(job)
    return order
