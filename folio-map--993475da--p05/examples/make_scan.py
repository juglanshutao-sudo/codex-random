"""Rebuild the authored image-only example. Optional: Pillow and ReportLab."""
from io import BytesIO
from math import sin
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

PAGES = [
    ("Cover", "North Inlet", "A tidal observation notebook"),
    ("i", "Contents", "Field notes / plates / register"),
    ("ii", "Observer's note", "Levels are illustrative measurements."),
    ("1", "First rise", "The gauge rises above the lower sill."),
    ("2", "Slack water", "The inner channel is nearly still."),
    ("3", "Ebb channel", "The outer markers clear the surface."),
    ("Plate", "East bank", "Level trace beside the east piling."),
    ("Plate", "West bank", "Level trace beside the west piling."),
    ("App-Z", "Gauge register", "Lower sill / benchmark 01"),
    ("App-AA", "Gauge register", "Middle sill / benchmark 02"),
    ("App-BB", "Gauge register", "Upper sill / benchmark 03"),
    ("1", "Supplement", "New series / comparison at noon"),
]

def build(path):
    pdf = canvas.Canvas(str(path), pagesize=(300, 390), invariant=1, pageCompression=1)
    pdf.setTitle("North Inlet / authored scan fixture")
    for i, (folio, title, note) in enumerate(PAGES):
        image = Image.new("L", (480, 624), 248)
        page = ImageDraw.Draw(image)
        def line(x, y, value, size=18):
            page.text((x, y), value, fill=28, font=ImageFont.load_default(size))
        line(38, 44, "FIELD RECORD  /  NORTH INLET", 15)
        page.line((38, 75, 440, 75), fill=105)
        line(38, 110, title, 35)
        line(38, 177, note, 16)
        for y in range(250, 420, 25):
            page.line((39, y, 441, y), fill=200)
        points = [(x, 330 + int(38*sin(x/58+i*.44) + 18*sin(x/27))) for x in range(40, 441)]
        page.line(points, fill=67, width=3)
        line(38, 455, "Illustrative series  /  interval 10 min", 13)
        line(38, 542, "NORTH INLET  /  FOLIO", 13)
        line(360, 535, folio, 19)
        buf = BytesIO()
        image.save(buf, format="PNG")
        pdf.drawImage(ImageReader(buf), 0, 0, 300, 390)
        if i in (0, 3, 6, 8, 11):
            pdf.bookmarkPage(f"sheet{i}")
            pdf.addOutlineEntry(title, f"sheet{i}", level=0)
        if i == 1:
            pdf.linkRect("Go to field notes", "sheet3", (19, 100, 180, 280), relative=0)
        pdf.showPage()
    pdf.save()

if __name__ == "__main__":
    build(Path(__file__).with_name("north-inlet.pdf"))
