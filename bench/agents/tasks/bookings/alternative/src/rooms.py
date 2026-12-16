import heapq


def minutes(clock: str) -> int:
    hours, _, rest = clock.partition(":")
    return int(hours) * 60 + int(rest)


def parse_booking(text: str) -> tuple:
    span, owner, priority = text.split()
    start, _, end = span.partition("-")
    return minutes(start), minutes(end), owner, int(priority)


def flatten(bookings: list) -> list:
    events = sorted(
        (start, end, owner, priority) for start, end, owner, priority in bookings if start < end
    )
    heap = []
    timeline = []
    index = 0
    time = events[0][0] if events else 0
    while index < len(events) or heap:
        while index < len(events) and events[index][0] <= time:
            start, end, owner, priority = events[index]
            heapq.heappush(heap, (-priority, start, owner, end))
            index += 1
        while heap and heap[0][3] <= time:
            heapq.heappop(heap)
        if not heap:
            if index == len(events):
                break
            time = events[index][0]
            continue
        _, _, owner, end = heap[0]
        upcoming = events[index][0] if index < len(events) else end
        until = min(end, upcoming)
        if timeline and timeline[-1][1] == time and timeline[-1][2] == owner:
            timeline[-1] = (timeline[-1][0], until, owner)
        else:
            timeline.append((time, until, owner))
        time = until
    return timeline
