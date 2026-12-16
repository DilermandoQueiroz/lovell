import re

UNITS = {"h": 3600, "m": 60}


def parse_duration(text):
    total = 0
    for amount, unit in re.findall(r"(\d+)([hm])", text):
        total += int(amount) * UNITS[unit]
    if total == 0 and "s" in text:
        raise KeyError(text)
    return total
