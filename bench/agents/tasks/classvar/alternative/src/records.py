import inspect
import typing

CLASS_VAR_PREFIXES = ("typing.ClassVar", "t.ClassVar", "ClassVar")


def is_class_var(annotation) -> bool:
    if isinstance(annotation, typing.ForwardRef):
        return is_class_var(annotation.__forward_arg__)
    text = str(annotation)
    if text.startswith(("'", '"')) and text.endswith(("'", '"')):
        text = text[1:-1]
    return text.startswith(CLASS_VAR_PREFIXES)


def fields(cls) -> tuple:
    annotations = inspect.get_annotations(cls)
    return tuple(name for name, annotation in annotations.items() if not is_class_var(annotation))


def record(cls):
    names = fields(cls)

    def __init__(self, *args, **kwargs):
        if len(args) > len(names):
            raise TypeError(f"expected at most {len(names)} arguments, got {len(args)}")
        values = dict(zip(names, args))
        for name, value in kwargs.items():
            if name not in names or name in values:
                raise TypeError(f"unexpected argument {name!r}")
            values[name] = value
        for name in names:
            if name not in values:
                if not hasattr(cls, name):
                    raise TypeError(f"missing argument {name!r}")
                values[name] = getattr(cls, name)
            setattr(self, name, values[name])

    def __repr__(self):
        inner = ", ".join(f"{name}={getattr(self, name)!r}" for name in names)
        return f"{cls.__name__}({inner})"

    def __eq__(self, other):
        if type(other) is not type(self):
            return NotImplemented
        return all(getattr(self, name) == getattr(other, name) for name in names)

    cls.__init__ = __init__
    cls.__repr__ = __repr__
    cls.__eq__ = __eq__
    cls.__fields__ = names
    return cls
