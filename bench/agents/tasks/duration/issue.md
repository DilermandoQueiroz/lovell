`parse_duration` understands hours and minutes (`"1h30m"` is 5400 seconds) but not seconds:
`"90s"` and `"1m30s"` raise. Add seconds. Input that is not a duration, such as `"abc"`, `""`
or `"5x"`, should raise `ValueError` instead of returning a wrong number.
