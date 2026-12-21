import gzip
import io
import tarfile

import acronyms

MAIN = "\\documentclass{article}\n\\begin{document}\n\\input{sections/intro}\n\\end{document}\n"
INTRO = "The XYZ and the GPU, % QRS\n"


def archive(files: dict[str, str]) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name, text in files.items():
            data = text.encode()
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def test_a_tar_source_is_flattened_from_its_main_file():
    files = acronyms.sources(archive({"main.tex": MAIN, "sections/intro.tex": INTRO}))
    main = acronyms.main_file(files)
    text = acronyms.flatten(main, files)

    assert main == "main.tex"
    assert acronyms.fires(text, acronyms.terms.COMMON) == ["XYZ"]
    assert acronyms.fires(text, set()) == ["XYZ", "GPU"]


def test_a_single_gzipped_file_or_a_pdf():
    assert set(acronyms.sources(gzip.compress(MAIN.encode()))) == {"main.tex"}
    assert acronyms.sources(b"%PDF-1.5") == {}


def test_the_listing_reads_ids_without_the_prefix():
    feed = (
        '<feed xmlns="http://www.w3.org/2005/Atom"><entry>'
        "<id>http://arxiv.org/abs/2612.00001v1</id><title> A\n title </title>"
        "<published>2026-12-20T00:00:00Z</published></entry></feed>"
    )

    [entry] = acronyms.listing(feed.encode())
    assert (entry["id"], entry["title"]) == ("2612.00001v1", "A title")
