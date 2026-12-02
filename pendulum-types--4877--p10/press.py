"""A small vector press. Both print formats use the same millimetre geometry."""
from html import escape
from math import cos, sin, tau
from pathlib import Path
import zlib

W, H = 297, 420
FACES = {
    "book": ("Times-Roman", "Georgia,serif"),
    "italic": ("Times-Italic", "Georgia,serif"),
    "sans": ("Helvetica", "Arial,sans-serif"),
    "bold": ("Helvetica-Bold", "Arial,sans-serif"),
    "mono": ("Courier", "monospace"),
}


def n(x):
    return f"{x:.3f}".rstrip("0").rstrip(".") or "0"


def rgb(hex_color):
    return " ".join(n(int(hex_color[i:i+2], 16)/255) for i in (1, 3, 5))


class Sheet:
    def __init__(self, title, description):
        self.title = title
        self.svg = [f'<title>{escape(title)}</title><desc>{escape(description)}</desc>']
        self.pdf = ["1 J 1 j"]

    def line(self, points, color, width=.25, fill=False):
        points = [(n(x), n(y)) for x,y in points]
        coords = " ".join(x + "," + y for x,y in points)
        if fill:
            self.svg.append(f'<polygon points="{coords}" fill="{color}"/>')
        else:
            self.svg.append(f'<polyline points="{coords}" stroke="{color}" stroke-width="{n(width)}" fill="none"/>')
        op = [f'{rgb(color)} {"rg" if fill else "RG"} {n(width)} w']
        op.extend(f'{x} {n(H-float(y))} {"l" if i else "m"}' for i,(x,y) in enumerate(points))
        op.append("h f" if fill else "S")
        self.pdf.append("\n".join(op))

    def dot(self, x, y, r, color):
        self.line([(x+r*cos(i*tau/24), y+r*sin(i*tau/24)) for i in range(24)], color, fill=True)

    def text(self, x, y, value, size, face="sans", color="#192e32"):
        value = str(value)
        weight = ' font-weight="bold"' if face == "bold" else ""
        style = ' font-style="italic"' if face == "italic" else ""
        self.svg.append(f'<text x="{n(x)}" y="{n(y)}" font-size="{n(size)}" font-family="{FACES[face][1]}" fill="{color}"{weight}{style}>{escape(value)}</text>')
        literal = value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        self.pdf.append(f'BT {rgb(color)} rg /{face} {n(size)} Tf 1 0 0 1 {n(x)} {n(H-y)} Tm ({literal}) Tj ET')

    def save_svg(self, path):
        body = "\n".join(self.svg)
        Path(path).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="420mm" viewBox="0 0 297 420" stroke-linecap="round" stroke-linejoin="round">{body}</svg>\n', encoding="utf-8")


def pdf_book(sheets, target):
    objects = []
    def obj(data):
        objects.append(data.encode("ascii") if isinstance(data, str) else data)
        return len(objects)
    obj("<< /Type /Catalog /Pages 2 0 R /PageLayout /SinglePage >>")
    obj("")
    font_refs = {name: obj(f"<< /Type /Font /Subtype /Type1 /BaseFont /{meta[0]} >>") for name,meta in FACES.items()}
    fonts = " ".join(f"/{name} {i} 0 R" for name,i in font_refs.items())
    pages = []
    scale = 72/25.4
    for sheet in sheets:
        data = zlib.compress((f"q {scale:.10f} 0 0 {scale:.10f} 0 0 cm\n"+"\n".join(sheet.pdf)+"\nQ").encode("ascii"), 9)
        stream = obj(f"<< /Length {len(data)} /Filter /FlateDecode >>\nstream\n".encode() + data + b"\nendstream")
        pages.append(obj(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W*scale:.6f} {H*scale:.6f}] /Resources << /Font << {fonts} >> >> /Contents {stream} 0 R >>"))
    objects[1] = ("<< /Type /Pages /Count "+str(len(pages))+" /Kids ["+" ".join(f"{i} 0 R" for i in pages)+"] >>").encode()
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for i,data in enumerate(objects,1):
        offsets.append(len(out))
        out.extend(f"{i} 0 obj\n".encode()+data+b"\nendobj\n")
    start = len(out)
    out.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode())
    out.extend("".join(f"{p:010d} 00000 n \n" for p in offsets).encode())
    out.extend(f"trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode())
    Path(target).write_bytes(out)
