def first_paragraph(text: str) -> str:
    end = text.find("\n\n")
    return text if end == -1 else text[:end]


def short_help(text: str, limit: int = 45) -> str:
    words = first_paragraph(text).split()
    if not words:
        return ""
    if words[0] == "\b":
        words = words[1:]
    total_length = 0
    last_index = len(words) - 1
    for i, word in enumerate(words):
        total_length += len(word) + (i > 0)
        if total_length > limit:
            break
        if word[-1] == "." and (i == last_index or not words[i + 1][0].islower()):
            return " ".join(words[: i + 1])
        if total_length == limit and i != last_index:
            break
    else:
        return " ".join(words)
    total_length += len("...")
    while i > 0:
        total_length -= len(words[i]) + (i > 0)
        if total_length <= limit:
            break
        i -= 1
    return " ".join(words[:i]) + "..."


def indent(text: str, prefix: str = "  ") -> str:
    return "\n".join(prefix + line if line else line for line in text.splitlines())
