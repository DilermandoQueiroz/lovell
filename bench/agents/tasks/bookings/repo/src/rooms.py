def minutes(clock: str) -> int:
    hours, _, rest = clock.partition(":")
    return int(hours) * 60 + int(rest)


def parse_booking(text: str) -> tuple:
    span, owner, priority = text.split()
    start, _, end = span.partition("-")
    return minutes(start), minutes(end), owner, int(priority)


def flatten(bookings: list) -> list:
    raise NotImplementedError
