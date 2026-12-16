Unpacking an archive into the filesystem root fails: `check_members("/", ["tmp/report.txt"])`
raises `ValueError: member 'tmp/report.txt' would be written outside '/'`, although `/tmp/report.txt`
is inside `/`. Members that really escape the destination, such as `../etc/passwd`, must still be
rejected.
