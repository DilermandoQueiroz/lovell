import gzip
import sys
import tarfile


def not_pax(path: str) -> list[str]:
    with gzip.open(path) as file:
        raw = file.read()
    with tarfile.open(path) as archive:
        members = archive.getmembers()
    if not members:
        raise SystemExit(f"{path}: the archive is empty")
    return [
        member.name
        for member in members
        if any(
            raw[start + 257 : start + 265] != tarfile.POSIX_MAGIC
            for start in (member.offset, member.offset_data - tarfile.BLOCKSIZE)
        )
    ]


def main(paths: list[str]) -> int:
    if not paths:
        print("no source distribution given")
        return 2
    failed = False
    for path in paths:
        if names := not_pax(path):
            failed = True
            print(f"{path}: {len(names)} members without pax headers, first {names[0]}")
            print("build with uv_build 0.13 or later")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
