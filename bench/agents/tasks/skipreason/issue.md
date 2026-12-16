`skip_reason` warns when a skip reason looks like a condition, because people often write
`skip("sys.platform == 'win32'")` when they meant `skipif`. The warning also fires when the reason
is given as a keyword, `Mark("skip", reason="needs os.fork")`, where it is clearly intentional and
cannot be silenced. Only a positional reason should be checked, and the warning should say that
passing the reason as a keyword argument disables it.
