import re


def slugify(text):
    lowered = text.lower()
    return re.sub(r"[^a-z0-9]", "-", lowered)
