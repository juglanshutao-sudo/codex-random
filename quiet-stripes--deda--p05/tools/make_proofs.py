"""Generate original print proofs via ReportLab PDF → Poppler PDF rasterizer."""
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw
from reportlab.graphics import renderPDF
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.barcode.eanbc import Ean13BarcodeWidget

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "samples"


def render(stem, payload, target, dpi=144):
    # PDF page coordinates in points. At 144 dpi each X becomes 3.5 pixels.
    width, height, xdim = 252, 88, 1.75
    drawing = Drawing(width, height)
    bar = Ean13BarcodeWidget(value=payload, x=49, y=8, barWidth=xdim,
                             quiet=False, barHeight=66,
                             fontSize=9, humanReadable=True)
    drawing.add(bar)
    with tempfile.TemporaryDirectory() as tmp:
        pdf = Path(tmp) / "proof.pdf"
        renderPDF.drawToFile(drawing, str(pdf))
        subprocess.run(["pdftoppm", "-r", str(dpi), "-png", "-singlefile", str(pdf), str(Path(tmp)/stem)], check=True)
        with Image.open(Path(tmp)/f"{stem}.png") as im:
            result = im.convert("L")
    result.save(target)
    return result


if __name__ == "__main__":
    original = render("label", "400638133393", OUT/"proof.png")
    with tempfile.TemporaryDirectory() as tmp:
        other = render("other", "978316148410", Path(tmp)/"other.png")
    invalid = original.copy()
    # Transplant the last right-hand character from an independently generated number.
    start, end = round(98+85*3.5), round(98+92*3.5)
    invalid.paste(other.crop((start, 0, end, other.height)), (start, 0))
    invalid.save(OUT/"checksum.png")
    split = original.copy()
    split.paste(other.crop((0, 84, other.width, other.height)), (0, 84))
    split.save(OUT/"disagree.png")
    # Intentionally change one module on selected rows; position from the PDF design.
    damaged = original.copy()
    ImageDraw.Draw(damaged).rectangle((98+12*3.5, 80, 98+13*3.5-1, 95), fill=0)
    damaged.save(OUT/"scuff.png")
    # A 288 dpi proof (7 pixels per X) with islands away from both module centers.
    with tempfile.TemporaryDirectory() as tmp:
        detail = render("detail", "400638133393", Path(tmp)/"detail.png", dpi=288)
    marks = ImageDraw.Draw(detail)
    marks.rectangle((344, 164, 345, 185), fill=255)
    marks.rectangle((425, 164, 425, 185), fill=0)
    detail.save(OUT/"offcenter.png")
