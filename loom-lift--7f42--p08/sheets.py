"""Paper pick sheets and a lossless, labelled structural drawdown."""
from base64 import b64encode
from hashlib import sha256
import math
import struct
import zlib

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas


def compact(values):
    ordered = sorted(values)
    parts = []
    while ordered:
        first = last = ordered.pop(0)
        while ordered and ordered[0] == last + 1:
            last = ordered.pop(0)
        parts.append(str(first) if last == first else f"{first}-{last}")
    return ", ".join(parts) or "none"


def fitted(canvas, text, x, y, width):
    """Wrap comma-separated items and keep even the largest supported list legible."""
    for size in (11, 10, 9, 8, 7):
        lines = [""]
        for item in text.split(", "):
            proposed = f"{lines[-1]}, {item}" if lines[-1] else item
            if lines[-1] and stringWidth(proposed, "Helvetica", size) > width:
                lines.append(item)
            else:
                lines[-1] = proposed
        if len(lines) <= 2:
            break
    canvas.setFont("Helvetica", size)
    for i, line in enumerate(lines):
        canvas.drawString(x, y + (len(lines) - 1) * 4 - i * (size + 1), line)


def pick_sheet(path, draft, mode, limit):
    canvas = Canvas(str(path), pagesize=A4, invariant=1, pageCompression=1)
    width, height = A4
    canvas.setTitle("Loom Lift | Pick sheet")
    pages = math.ceil(len(draft.raised) / 20)
    ink = HexColor("#162722")
    muted = HexColor("#43564e")
    for page in range(pages):
        start = page * 20 + 1
        stop = min(start + 19, len(draft.raised))
        canvas.setFillColor(muted)
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawString(40, height - 39, "LOOM LIFT   /   WEAVING RECORD")
        canvas.drawRightString(width - 40, height - 39, f"PAGE {page + 1} / {pages}")
        canvas.setFillColor(ink)
        canvas.setFont("Times-Bold", 28)
        canvas.drawString(40, height - 77, f"Picks {start} - {stop}")
        canvas.setFont("Helvetica", 10)
        canvas.drawString(40, height - 99, f"{draft.shafts} shafts   /   {len(draft.threading)} warp ends   /   "
                          f"{len(draft.raised)} picks   /   {draft.form}")
        canvas.drawString(40, height - 116, f"Source shed: {'rising' if draft.rising else 'sinking'}."
                          "   Raised shafts = physical up position.")
        canvas.setLineWidth(1)
        canvas.line(40, height - 133, width - 40, height - 133)
        canvas.setFont("Helvetica-Bold", 9)
        for x, head in [(40, "DONE"), (88, "PICK"), (144, "RAISED SHAFTS"), (398, "TREADLES PRESSED")]:
            canvas.drawString(x, height - 150, head)
        for pick in range(start, stop + 1):
            y = height - 173 - (pick - start) * 28
            canvas.setStrokeColor(ink)
            canvas.setLineWidth(0.8)
            canvas.rect(42, y - 1, 10, 10, fill=0)
            canvas.setFont("Helvetica-Bold", 12)
            canvas.drawString(88, y, str(pick))
            fitted(canvas, compact(draft.raised[pick - 1]), 144, y, 240)
            pedals = "n/a" if draft.treadling is None else compact(draft.treadling[pick - 1])
            fitted(canvas, pedals, 398, y, width - 440)
            canvas.setStrokeColor(HexColor("#bfc9c4"))
            canvas.setLineWidth(0.45)
            canvas.line(40, y - 11, width - 40, y - 11)
        canvas.setFillColor(muted)
        canvas.setFont("Helvetica", 9)
        # Built-in PDF fonts are Latin-1; escape other names so every character stays identifiable.
        label = draft.source.encode("ascii", "backslashreplace").decode("ascii")
        label = "".join(c if c.isprintable() else ascii(c)[1:-1] for c in label)
        if stringWidth(label, "Helvetica", 9) > width - 130:
            while stringWidth(label + "...", "Helvetica", 9) > width - 130:
                label = label[:-1]
            label += "..."
        canvas.drawString(40, 67, "Source file: " + label)
        canvas.drawString(40, 52, f"Float audit: {mode}   /   limit {limit} crossings   /   see floats.csv")
        canvas.drawString(40, 37, f"Source SHA-256: {draft.fingerprint[:20]}   /   Numbering follows the WIF.")
        canvas.showPage()
    canvas.save()


def raster_png(grid):
    def chunk(tag, payload):
        return (struct.pack(">I", len(payload)) + tag + payload +
                struct.pack(">I", zlib.crc32(tag + payload)))
    width, height = len(grid[0]), len(grid)
    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    palette = bytes.maketrans(b"\0\1", bytes((243, 37)))
    pixels = b"".join(b"\0" + row.translate(palette) for row in grid)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
            chunk(b"IDAT", zlib.compress(pixels, 9)) + chunk(b"IEND", b""))


def drawdown(path, grid):
    ends, picks = len(grid[0]), len(grid)
    cell = max(1, min(32, 850 // max(ends, picks)))
    w, h = ends * cell, picks * cell
    encoded = b64encode(raster_png(grid)).decode()
    total_w = max(430, w + 95)
    left, top = 64, 84
    pieces = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
              f'width="{total_w}" height="{h + 134}" viewBox="0 0 {total_w} {h + 134}">',
              '<title>Front-face structural drawdown</title>',
              '<rect width="100%" height="100%" fill="#fff"/>',
              '<g font-family="sans-serif" fill="#19352a">',
              '<text x="20" y="28" font-size="20" font-weight="bold">Structural drawdown</text>',
              f'<text x="20" y="50" font-size="12">{ends} ends left to right / {picks} picks top to bottom</text>',
              f'<image id="cloth" x="{left}" y="{top}" width="{w}" height="{h}" preserveAspectRatio="none" '
              f'image-rendering="pixelated" style="image-rendering:pixelated" xlink:href="data:image/png;base64,{encoded}"/>']
    for count, vertical in [(ends, False), (picks, True)]:
        step = max(1, math.ceil(37 / cell))
        for i in range(0, count, step):
            pos = (i + 0.5) * cell
            x, y = (left - 7, top + pos + 4) if vertical else (left + pos, top - 6)
            anchor = "end" if vertical else "middle"
            pieces.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="10">{i+1}</text>')
    if cell >= 8:
        cmds = [f"M{left + i*cell} {top}v{h}" for i in range(ends+1)]
        cmds += [f"M{left} {top + i*cell}h{w}" for i in range(picks+1)]
        pieces.append(f'<path d="{" ".join(cmds)}" fill="none" stroke="#b3b3b3" stroke-width="0.6"/>')
    pieces.append(f'<text x="{left}" y="{top+h+29}" font-size="12">Dark = warp above / light = weft above</text></g></svg>')
    path.write_text("\n".join(pieces), encoding="utf-8")
