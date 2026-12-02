"""Check printable exports using independent PDF rasterization and source colors."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from verify import DEMO, ROOT, read_tsv


def run(*args):
    return subprocess.run([str(a) for a in args], check=True, capture_output=True)


def raster_center(pdf, page, temp):
    prefix = temp / "raster"
    run("pdftoppm", "-f", page, "-l", page, "-singlefile", "-scale-to-x", 794,
        "-scale-to-y", 1123, pdf, prefix)
    with prefix.with_suffix(".ppm").open("rb") as stream:
        assert stream.readline().strip() == b"P6"
        assert stream.readline().split() == [b"794", b"1123"]
        assert stream.readline().strip() == b"255"
        rgb = stream.read()
    def sample(x, y):
        address = 3 * (y * 794 + x)
        return tuple(rgb[address:address+3])
    return sample


def check_pdf(pdf, direction, folio, score, temp):
    meta = run("pdfinfo", pdf).stdout.decode()
    assert "Pages:           2" in meta and "(A4)" in meta
    ink = {t["id"]: tuple(bytes.fromhex(t["ink"][1:])) for t in score["threads"]}
    rows = read_tsv(folio / direction / "ledger.tsv")
    for page in (1, 2):
        sample = raster_center(pdf, page, temp)
        for k, row in enumerate(rows[(page-1)*14:page*14]):
            lane = abs(int(row["generator"]))
            x, y = 257 + (lane - 2.5) * 56, 351 + k * 40 + 20
            # The center of every chart crossing must show its actual top cord color.
            pixel = sample(round(x), y)
            assert max(abs(a-b) for a,b in zip(pixel, ink[row["over"]])) < 18, (
                pdf.name, page, row["step"], row["over"], pixel)
    print(f"{pdf.name} · 2 A4 leaves · 28 raster crossing centers match top-cord ink")


if __name__ == "__main__":
    score = json.loads(DEMO.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as td:
        temp = Path(td)
        folio = temp / "folio"
        run(sys.executable, "-B", ROOT / "knotfolio.py", DEMO, folio)
        for direction in ("make", "unmake"):
            fresh = temp / f"fresh-{direction}.pdf"
            run(sys.executable, "-B", ROOT / "print_book.py", folio, direction, fresh)
            check_pdf(fresh, direction, folio, score, temp)
            check_pdf(ROOT / "evidence" / f"undertow-{direction}.pdf", direction, folio, score, temp)
