"""Independently decode the physical PNG strips in an Edge Folio print file."""
import argparse
import base64
import hashlib
import io
import re
import json
from html.parser import HTMLParser
from pathlib import Path
from PIL import Image


class Sheets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.pages = []
        self.root = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.root = attrs
        elif tag == "section" and attrs.get("class") == "sheet":
            self.pages.append([])
        elif tag == "image":
            if not self.pages:
                raise ValueError("strip outside print sheet")
            self.pages[-1].append(attrs)


def reconstruct(data):
    doc = Sheets()
    doc.feed(data)
    if doc.root.get("data-format") != "edge-folio-print-1":
        raise ValueError("print format unsupported")
    n = int(doc.root["data-count"])
    pitch = float(doc.root["data-pitch"])
    band = round(pitch * 8)
    if n not in [8,12,24,36,48,64,96] or pitch not in [.5,.75,1,1.25,1.5,2,2.5] or len(doc.pages) != n//2:
        raise ValueError("invalid dimensions or number of sheets")
    proof = {s:Image.new("RGB",(992, n*band)) for s in ["front","back"]}
    for page, strips in enumerate(doc.pages):
        found = set()
        expected = {(2*page+i,s) for i in [1,2] for s in ["front","back"]}
        for attrs in strips:
            leaf, side = int(attrs["data-leaf"]), attrs["data-side"]
            key = (leaf,side)
            if key not in expected or key in found:
                raise ValueError("missing/duplicate/out-of-order leaf")
            found.add(key)
            x,y = (181-pitch if side=="front" else 28.25), (18 if leaf%2 else 155)
            if tuple(float(attrs[k]) for k in ("x","y","width","height")) != (x,y,pitch+.75,124):
                raise ValueError("physical placement does not agree with trim geometry")
            header, body = attrs["href"].split(",",1)
            if header != "data:image/png;base64":
                raise ValueError("expected PNG")
            with Image.open(io.BytesIO(base64.b64decode(body,validate=True))) as im:
                if im.format != "PNG" or im.size != (band+6, 992):
                    raise ValueError("invalid strip size")
                if side == "front":
                    strip = im.crop((0,0,band,992)).transpose(Image.Transpose.TRANSPOSE)
                    row = leaf-1
                else:
                    strip = im.crop((6,0,6+band,992)).transpose(Image.Transpose.ROTATE_90)
                    row = n-leaf
                proof[side].paste(strip, (0,row*band))
        if found != expected:
            raise ValueError("incomplete sheet")
    # Pin all geometry-bearing markup, including parent transforms, crop marks
    # and @media print CSS. Compare PNG contents independently in the caller.
    layout = re.sub(r' href="data:image/png;base64,[A-Za-z0-9+/=]+"', ' href=""', data)
    layout = layout.replace("\r\n","\n").replace("\r","\n")
    fingerprints=json.loads(Path(__file__).with_name("layout-sha256.json").read_text())
    if hashlib.sha256(layout.encode()).hexdigest()!=fingerprints[f"{n}/{pitch:g}"]:
        raise ValueError("changed print layout, transform, crop mark or print style")
    return proof


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("print_file", type=Path)
    ap.add_argument("output_dir", type=Path)
    args = ap.parse_args()
    proofs = reconstruct(args.print_file.read_text())
    args.output_dir.mkdir(parents=True,exist_ok=True)
    for side, image in proofs.items():
        image.save(args.output_dir/(side+".png"))
    print(json.dumps({"sides":list(proofs), "size":proofs["front"].size}))
