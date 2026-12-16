`@record` must not turn class variables into fields. It skips `ClassVar[int]` and the quoted
`"ClassVar[int]"`, but an annotation that arrives as a `typing.ForwardRef`, such as
`ForwardRef("ClassVar[int]")` (what newer annotation formats and some tools hand over), becomes a
field: `__init__` then requires it as an argument.
