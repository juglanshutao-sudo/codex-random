"""V0: two paper windows, one image placement in exact physical coordinates."""
from io import BytesIO
from pathlib import Path
import sys

import fitz
from PIL import Image, ImageDraw
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


def main(path):
    image = Image.new("RGB", (503, 150), "white")
    draw = ImageDraw.Draw(image)
    for x in range(0, 503, 17):
        draw.rectangle((x, 0, x + 8, 149), fill="#274b46")
    draw.polygon(((0, 5), (470, 25), (320, 120)), fill="#c14922")
    archive = BytesIO()
    pdf = canvas.Canvas(archive, pagesize=(100*mm, 70*mm), invariant=True)
    for origin in (0, 82):
        pdf.saveState()
        clip = pdf.beginPath()
        clip.rect(4*mm, 5*mm, 92*mm, 60*mm)
        pdf.clipPath(clip, stroke=0)
        pdf.drawImage(ImageReader(image), (4-origin)*mm, (65-171*150/503)*mm,
                      width=171*mm, height=171*150/503*mm)
        pdf.restoreState()
        pdf.showPage()
    pdf.save()
    Path(path).write_bytes(archive.getvalue())
    with fitz.open(stream=archive.getvalue(), filetype="pdf") as doc:
        px = [p.get_pixmap(matrix=fitz.Matrix(25.4/72*4, 25.4/72*4)) for p in doc]
        samples = [(x, y) for x in range(84, 91) for y in range(4, 45, 2)]
        errors = []
        for x, y in samples:
            a = px[0].pixel(4*(4+x), 4*(5+y))
            b = px[1].pixel(4*(4+x-82), 4*(5+y))
            errors.append(max(abs(i-j) for i, j in zip(a, b)))
        print(f"{len(doc)} sheets; {len(samples)} overlap pixels; mean RGB max-channel error {sum(errors)/len(errors):.3f}; max {max(errors)}; 171 mm target")


if __name__ == "__main__":
    main(sys.argv[1])
