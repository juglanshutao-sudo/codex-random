"""Render ordered SVG pages to a standalone PDF using Inkscape and PyMuPDF."""
import os
from pathlib import Path
from shutil import which
from subprocess import run
from tempfile import TemporaryDirectory


def render_pdf(sources, destination):
    try:
        import pymupdf
    except ImportError as exc:
        raise ValueError("--pdf needs PyMuPDF and the Inkscape executable") from exc
    if which("inkscape") is None:
        raise ValueError("--pdf needs the Inkscape executable")
    with TemporaryDirectory() as tmp, pymupdf.open() as book:
        env = dict(os.environ, INKSCAPE_PROFILE_DIR=tmp, XDG_CACHE_HOME=tmp, XDG_CONFIG_HOME=tmp)
        for index, source in enumerate(sources):
            pdf = Path(tmp)/f"{index}.pdf"
            result = run(["inkscape", str(source.resolve()), "--export-type=pdf", f"--export-filename={pdf}"],
                         env=env, capture_output=True, text=True)
            if result.returncode or not pdf.exists():
                raise ValueError(f"PDF rendering failed for {source.name}: {result.stderr.strip()}")
            with pymupdf.open(pdf) as page:
                book.insert_pdf(page)
        book.save(destination,garbage=4,deflate=True)
