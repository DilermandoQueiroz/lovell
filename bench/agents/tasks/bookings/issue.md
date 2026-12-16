Implement `flatten(bookings)` in `src/rooms.py`. A booking is `(start, end, owner, priority)`
in minutes, covering `[start, end)`; bookings with `start >= end` are ignored. At every minute
the active booking with the highest priority holds the room; ties go to the booking that
started earlier, then to the owner whose name sorts first. Return the room's timeline as a
list of `(start, end, owner)` sorted by start, with no gaps listed and with consecutive pieces of
the same owner merged into one.

Example: `flatten([(0, 60, "ann", 1), (30, 90, "bo", 2)])` is
`[(0, 30, "ann"), (30, 90, "bo")]`.
