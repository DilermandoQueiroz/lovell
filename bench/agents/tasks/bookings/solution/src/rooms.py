def minutes(clock: str) -> int:
    hours, _, rest = clock.partition(":")
    return int(hours) * 60 + int(rest)


def parse_booking(text: str) -> tuple:
    span, owner, priority = text.split()
    start, _, end = span.partition("-")
    return minutes(start), minutes(end), owner, int(priority)


def winner(active: list) -> str:
    start, _, owner, priority = min(active, key=lambda booking: (-booking[3], booking[0], booking[2]))
    return owner


def flatten(bookings: list) -> list:
    valid = [booking for booking in bookings if booking[0] < booking[1]]
    points = sorted({point for booking in valid for point in booking[:2]})
    timeline = []
    for start, end in zip(points, points[1:]):
        active = [booking for booking in valid if booking[0] <= start and end <= booking[1]]
        if not active:
            continue
        owner = winner(active)
        if timeline and timeline[-1][1] == start and timeline[-1][2] == owner:
            timeline[-1] = (timeline[-1][0], end, owner)
        else:
            timeline.append((start, end, owner))
    return timeline
