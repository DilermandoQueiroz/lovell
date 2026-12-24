import gzip
import io
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


def check(*paths):
    script = ROOT / ".github/check_sdist.py"
    return subprocess.run([sys.executable, script, *paths], capture_output=True, text=True)


def archive(path, format):
    with tarfile.open(path, "w:gz", format=format) as file:
        for name in ("lovell-1/PKG-INFO", "lovell-1/" + "long/" * 30 + "é.py"):
            member = tarfile.TarInfo(name)
            member.size = 5
            file.addfile(member, io.BytesIO(b"text\n"))
    return path


@pytest.mark.parametrize(("format", "code"), [(tarfile.PAX_FORMAT, 0), (tarfile.GNU_FORMAT, 1)])
def test_only_a_source_distribution_with_pax_headers_passes(tmp_path, format, code):
    result = check(archive(tmp_path / "lovell-1.tar.gz", format))

    assert result.returncode == code, result.stdout + result.stderr
    assert ("2 members without pax headers" in result.stdout) == bool(code)


def test_every_header_counts(tmp_path):
    gnu, pax = (
        gzip.decompress(archive(tmp_path / f"{format}.tar.gz", format).read_bytes())
        for format in (tarfile.GNU_FORMAT, tarfile.PAX_FORMAT)
    )
    first_member = 2 * tarfile.BLOCKSIZE
    repeated = tmp_path / "repeated.tar.gz"
    repeated.write_bytes(gzip.compress(gnu[:first_member] + pax))
    long_name = gnu[first_member:]
    magic = long_name.rindex(b"ustar  \0")
    extension = tmp_path / "extension.tar.gz"
    extension.write_bytes(
        gzip.compress(pax[:first_member] + with_posix_header(long_name, magic - 257))
    )

    assert "1 members without pax headers" in check(repeated).stdout
    assert "1 members without pax headers" in check(extension).stdout


def with_posix_header(raw, start):
    header = bytearray(raw[start : start + tarfile.BLOCKSIZE])
    header[257:265] = tarfile.POSIX_MAGIC
    header[148:156] = b" " * 8
    header[148:156] = b"%06o\0 " % sum(header)
    return raw[:start] + bytes(header) + raw[start + tarfile.BLOCKSIZE :]


def test_an_empty_source_distribution_fails(tmp_path):
    path = tmp_path / "empty.tar.gz"
    tarfile.open(path, "w:gz").close()

    assert check(path).returncode == 1


def test_a_missing_source_distribution_fails():
    assert check().returncode == 2
    assert check("dist/*.tar.gz").returncode != 0


def test_the_workflow_checks_the_format_between_the_build_and_the_upload():
    workflow = (ROOT / ".github/workflows/publish.yml").read_text(encoding="utf-8")
    steps = [
        "run: uv build",
        "run: python3 .github/check_sdist.py dist/*.tar.gz",
        "run: uv publish",
    ]
    positions = [workflow.index(step) for step in steps]

    assert positions == sorted(positions)
