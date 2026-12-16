import heapq
from collections import defaultdict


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
    unknown = {job for pair in dependencies for job in pair} - priorities.keys()
    if unknown:
        raise ValueError(f"unknown jobs: {sorted(unknown)}")
    followers = defaultdict(set)
    for before, after in dependencies:
        followers[before].add(after)
    indegree = {job: 0 for job in priorities}
    for before in followers:
        for after in followers[before]:
            indegree[after] += 1
    heap = [(priorities[job], job) for job, count in indegree.items() if count == 0]
    heapq.heapify(heap)
    order = []
    while heap:
        _, job = heapq.heappop(heap)
        order.append(job)
        for after in followers[job]:
            indegree[after] -= 1
            if indegree[after] == 0:
                heapq.heappush(heap, (priorities[after], after))
    if len(order) < len(priorities):
        raise CycleError(sorted(set(priorities) - set(order)))
    return order
