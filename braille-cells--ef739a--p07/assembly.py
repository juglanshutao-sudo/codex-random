#!/usr/bin/env python3
"""Render a sighted assembly key from the verified PEF and its cell proof."""
import argparse
from pathlib import Path
from xml.etree import ElementTree as ET

from readback import NS, check


def write_key(pef, proof, output):
    page_count, dots = check(pef, proof)
    rows = proof.read_text(encoding="utf-8").splitlines()
    volume = ET.parse(pef).find("p:body/p:volume", NS)
    cols, height = int(volume.get("cols")), int(volume.get("rows"))
    across = (len(rows[0]) + cols - 1) // cols
    down = page_count // across
    tile_w, tile_h = 3 * cols + 2, 4 * height + 5
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg",
                     viewBox=f"0 0 {tile_w*across} {tile_h*down}", role="img")
    ET.SubElement(svg, "title").text = "PEF sheet assembly key"
    ET.SubElement(svg, "desc").text = "Sheet order and decoded raised dots, with blank padding preserved."
    panels = []
    for i in range(page_count):
        tx, ty = i % across, i // across
        panel = ET.SubElement(svg, "g", id=f"sheet-{i+1}", transform=f"translate({tx*tile_w} {ty*tile_h})")
        ET.SubElement(panel, "rect", x=".25", y=".25", width=str(tile_w-.5), height=str(tile_h-.5),
                      fill="#fffef8", stroke="#62767a", **{"stroke-width": ".2"})
        ET.SubElement(panel, "text", x="1", y="2.5", fill="#253e46",
                      **{"font-family": "sans-serif", "font-size": "2"}).text = str(i+1)
        panels.append(panel)
    for x, y in sorted(dots, key=lambda p: (p[1],p[0])):
        cell_x, dx = divmod(x, 2)
        cell_y, dy = divmod(y, 3)
        tx, local_x = divmod(cell_x, cols)
        ty, local_y = divmod(cell_y, height)
        ET.SubElement(panels[ty*across+tx], "circle", cx=str(1.5+3*local_x+dx),
                      cy=str(4+4*local_y+dy), r=".38", fill="#172d34")
    encoded = ET.tostring(svg, encoding="utf-8", xml_declaration=True)
    with output.open("xb") as stream:
        stream.write(encoded)
    return page_count, len(dots)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("pef", "proof", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    try:
        pages, count = write_key(args.pef, args.proof, args.output)
    except (ValueError, OSError, ET.ParseError) as error:
        parser.exit(2, f"assembly: {error}\n")
    print(f"{pages} numbered sheets, {count} decoded raised dots")
