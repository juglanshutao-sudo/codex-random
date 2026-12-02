#!/usr/bin/env python3
"""Reassemble this plotter's PEF sheets and compare every cell with its Unicode proof."""
import argparse
from pathlib import Path
import unicodedata
from xml.etree import ElementTree as ET

NS = {"p": "http://www.daisy.org/ns/2008/pef", "dc": "http://purl.org/dc/elements/1.1/"}
OFFSETS = dict(zip("123456", [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2)]))


def check(pef, proof, dimensions=None):
    rows = proof.read_text(encoding="utf-8").splitlines()
    if not rows or not rows[0] or any(len(r) != len(rows[0]) for r in rows):
        raise ValueError("expected rectangular, nonempty proof")
    w, h = len(rows[0]), len(rows)
    if dimensions is None:
        dimensions = (2*w, 3*h)
    dw, dh = dimensions
    if (w, h) != ((dw+1)//2, (dh+2)//3):
        raise ValueError("proof cell count differs from supplied dot dimensions")
    root = ET.parse(pef).getroot()
    if root.tag != f"{{{NS['p']}}}pef" or root.get("version") != "2008-1":
        raise ValueError("expected PEF 2008-1")
    fmt = root.findtext("p:head/p:meta/dc:format", namespaces=NS)
    ident = root.findtext("p:head/p:meta/dc:identifier", namespaces=NS)
    if fmt != "application/x-pef+xml" or not ident:
        raise ValueError("missing PEF metadata")
    # The writer emits a single flat hierarchy; an unrecognized child can
    # contain extra graphic content that a row-only comparison would miss.
    pef_tag = "{" + NS["p"] + "}"
    hierarchy = {"body": "volume", "volume": "section", "section": "page", "page": "row"}
    for parent, child in hierarchy.items():
        for element in root.iter(pef_tag + parent):
            if any(node.tag != pef_tag + child for node in element):
                raise ValueError(f"unexpected child of {parent}, expected {child}")
    if [node.tag for node in root] != [pef_tag + "head", pef_tag + "body"]:
        raise ValueError("unexpected PEF root structure")
    volumes = root.findall("p:body/p:volume", NS)
    if len(volumes) != 1:
        raise ValueError("expected one volume")
    vol = volumes[0]
    if vol.get("duplex") != "false" or vol.get("rowgap") != "0":
        raise ValueError("expected single-sided sheets with zero rowgap")
    cols, lines = int(vol.get("cols", 0)), int(vol.get("rows", 0))
    if min(cols, lines) < 1:
        raise ValueError("invalid volume dimensions")
    sections = vol.findall("p:section", NS)
    if len(sections) != 1 or sections[0].attrib:
        raise ValueError("expected one section inheriting the volume settings")
    pages = sections[0].findall("p:page", NS)
    across, down = (w+cols-1)//cols, (h+lines-1)//lines
    if len(pages) != across*down:
        raise ValueError("page count differs from proof layout")
    dots = set()
    for number, page in enumerate(pages):
        page_rows = page.findall("p:row", NS)
        if page.attrib or len(page_rows) != lines:
            raise ValueError(f"page {number+1}: wrong row count or overridden settings")
        for ly, element in enumerate(page_rows):
            y = (number//across)*lines + ly
            content = element.text or ""
            if len(content) != cols or element.attrib or len(element):
                raise ValueError(f"page {number+1} row {ly+1}: wrong width or markup")
            for lx, ch in enumerate(content):
                x = (number%across)*cols + lx
                if not 0x2800 <= ord(ch) <= 0x283f:
                    raise ValueError(f"page {number+1}: non-six-dot character")
                expected = rows[y][x] if y < h and x < w else "⠀"
                if ch != expected:
                    raise ValueError(f"page {number+1}: cell ({x},{y}) differs from proof")
                if ch != "⠀":
                    for d in unicodedata.name(ch).split("-")[-1]:
                        dx, dy = OFFSETS[d]
                        dot = (x*2+dx, y*3+dy)
                        if dot[0] >= dw or dot[1] >= dh:
                            raise ValueError(f"raised dot in partial-cell padding at {dot}")
                        dots.add(dot)
    return len(pages), dots


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pef", type=Path)
    parser.add_argument("proof", type=Path)
    parser.add_argument("--dots", type=int, nargs=2, metavar=("WIDTH", "HEIGHT"),
                        help="also check padding inside the final row and column of cells")
    args = parser.parse_args()
    try:
        pages, dots = check(args.pef, args.proof, args.dots)
        print(f"{pages} sheets matched the proof; {len(dots)} raised dots reconstructed")
    except (ValueError, OSError, ET.ParseError) as exc:
        parser.exit(2, f"readback: {exc}\n")


if __name__ == "__main__":
    main()
