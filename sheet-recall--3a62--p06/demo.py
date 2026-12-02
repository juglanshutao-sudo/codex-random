"""Make the fictional Field Ledger sample, freeze a run, and replay a jam call."""
import argparse
from pathlib import Path
import math
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
import pymupdf as fitz

from recall import new_folder, freeze, recall


def specimen(dest):
    # Original synthetic field notes. Half-letter logical pages make US Letter stock.
    w, h = 396, 612
    c = canvas.Canvas(str(dest), pagesize=(w, h), invariant=1)
    c.setTitle("Field Ledger / Mill Creek, volume 03")
    teal = HexColor("#134C46")
    red = HexColor("#B34E31")
    paper = HexColor("#F6F3E9")
    stations = [
        ("Mill Creek", "Field ledger", "Twelve observations along a fictional tidal channel."),
        ("Gate post", "08.12", "A pencil line marks the morning water level."),
        ("Reed bed", "08.39", "The bank holds a thin band of fine silt."),
        ("Wire bridge", "09.04", "A cable shadow divides the stream in two."),
        None,
        ("Old culvert", "09.50", "The outflow carries a single bent reed."),
        ("Silt shelf", "10.17", "A narrow shelf appears at the inside bend."),
        ("Tide gate", "10.42", "The timber doors are open a hand's width."),
        ("Gravel bar", "11.06", "Dry gravel reaches the third survey stake."),
        ("Salt meadow", "11.34", "Shallow pans reflect an unbroken sky."),
        ("North bank", "11.58", "A new thread of water crosses the mud."),
        ("Return path", "12.21", "The last stake stands clear of the channel."),
        None,
    ]
    for i, item in enumerate(stations, 1):
        if item:
            name, stamp, note = item
            c.setFillColor(paper)
            c.rect(0, 0, w, h, fill=1, stroke=0)
            c.setFillColor(teal)
            c.setFont("Helvetica-Bold", 9)
            c.drawString(27, h - 38, "FIELD LEDGER     /     MILL CREEK")
            c.setFont("Courier", 9)
            c.drawRightString(w - 26, h - 38, "VOLUME 03")
            c.setStrokeColor(teal)
            c.line(27, h-47, w-27, h-47)
            c.setFont("Times-Bold", 40)
            c.drawString(25, h-121, name)
            c.setFont("Courier", 12)
            c.drawString(28, h-145, stamp)
            # An original diagram of the hypothetical local cross-section.
            for row in range(9):
                path = c.beginPath()
                for x in range(0, 341, 4):
                    y = 255 + 8 * row + 23 * math.sin(x / 74 + i * .35 + row * .09) + 11 * math.cos(x / 31 + row / 5)
                    if x == 0:
                        path.moveTo(28+x, y)
                    else:
                        path.lineTo(28+x, y)
                c.setStrokeColor(teal)
                c.drawPath(path)
            c.setFillColor(red)
            c.circle(83 + 9*i, 287, 3, fill=1, stroke=0)
            c.setFont("Helvetica-Bold", 9)
            c.drawString(28, 208, "TRANSECT   /   SCHEMATIC")
            c.setFillColor(teal)
            c.setFont("Times-Roman", 13)
            c.drawString(28, 171, note)
            c.line(27, 59, w-27, 59)
            c.setFont("Courier", 9)
            c.drawString(28, 39, "FIELD COPY   /   FICTIONAL SURVEY")
            c.setFont("Helvetica-Bold", 16)
            c.drawRightString(w - 28, 37, str(i).zfill(2))
        c.showPage()
    c.save()


def build(output):
    with new_folder(output) as folder:
        source = folder / "field-ledger.pdf"
        specimen(source)
        freeze(source, folder / "run", 8, "compact", "MILL CREEK 03")
        result = recall(folder / "run", "1,2,8,13,2", folder / "repair", source)
        assert [s["press_faces"] for s in result["sheets"]] == [[1, 2], [7, 8]]
        with fitz.open(folder / "repair" / "ticket.pdf") as doc:
            doc[0].get_pixmap(matrix=fitz.Matrix(1, 1), alpha=False).save(folder / "ticket-preview.png")
        with fitz.open(folder / "repair" / "repair.pdf") as doc:
            doc[0].get_pixmap(matrix=fitz.Matrix(.8, .8), alpha=False).save(folder / "front-preview.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new output folder")
    build(parser.parse_args().directory)
