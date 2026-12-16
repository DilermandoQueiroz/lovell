import re
import warnings

CONDITION = re.compile(r"==|!=|<=|>=|<|>|\bnot\b|\band\b|\bor\b|\bsys\.|\bos\.")


class SkipReasonWarning(UserWarning):
    pass


class Mark:
    def __init__(self, name: str, *args, **kwargs):
        self.name = name
        self.args = args
        self.kwargs = kwargs


def looks_like_condition(text: str) -> bool:
    return bool(CONDITION.search(text))


def skip_reason(marks: list):
    for mark in marks:
        if mark.name != "skip":
            continue
        reason = mark.args[0] if mark.args else mark.kwargs.get("reason", "unconditional skip")
        positional = bool(mark.args) and "reason" not in mark.kwargs
        if positional and isinstance(reason, str) and looks_like_condition(reason):
            warnings.warn(
                f"The reason {reason!r} of skip looks like a condition. Did you mean skipif? "
                "If intentional, pass reason as a keyword argument to disable this warning.",
                SkipReasonWarning,
                stacklevel=2,
            )
        return reason
    return None
