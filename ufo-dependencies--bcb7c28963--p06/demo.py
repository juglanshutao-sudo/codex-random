"""Create an original two-layer source for a hand-off demonstration."""
import argparse
import base64
from pathlib import Path
import plistlib
from xml.etree import ElementTree as ET


def plist(path, value):
    path.write_bytes(plistlib.dumps(value))


def glyph(name, contours=(), components=(), image=None):
    root = ET.Element("glyph", name=name, format="2")
    ET.SubElement(root, "advance", width="680")
    if image:
        ET.SubElement(root, "image", fileName=image)
    outline = ET.SubElement(root, "outline")
    for points in contours:
        contour = ET.SubElement(outline, "contour")
        for x, y in points:
            ET.SubElement(contour, "point", x=str(x), y=str(y), type="line")
    for base, transform in components:
        ET.SubElement(outline, "component", base=base, **transform)
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def create(path):
    path.mkdir()
    plist(path / "metainfo.plist", {"creator": "org.ufo-dependencies.demo", "formatVersion": 3})
    plist(path / "layercontents.plist", [["Ink", "glyphs"], ["Pencil", "glyphs.pencil"]])
    plist(path / "fontinfo.plist", {"familyName": "Quarry Hand", "unitsPerEm": 1000,
                                    "descender": -200, "ascender": 800})
    png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAAAAABzpdGLAAAAIUlEQVR4nGP8z4AOmOAs"
                           "RkwhLKroJcSA6VTG/xisQeFUADlFBB+Rt0+FAAAAAElFTkSuQmCC")
    (path / "images").mkdir()
    (path / "images" / "registration.png").write_bytes(png)
    triangle = [(70, 0), (286, 700), (378, 700), (600, 0), (476, 0), (419, 182),
                (248, 182), (190, 0)]
    stem = [(282, 284), (390, 284), (334, 520)]
    for directory in ("glyphs", "glyphs.pencil"):
        folder = path / directory
        folder.mkdir()
        records = {
            "A": glyph("A", [triangle, stem]),
            "tick": glyph("tick", [[(0, 0), (105, 95), (165, 95), (60, 0)]],
                          image="registration.png"),
            "Aacute": glyph("Aacute", components=[("A", {}), ("tick", {"xOffset": "312",
                                                                      "yOffset": "705"})]),
            "Agrave": glyph("Agrave", components=[("A", {}), ("tick", {"xScale": "-1",
                                                                      "xOffset": "352",
                                                                      "yOffset": "705"})]),
            "badge": glyph("badge", components=[("Aacute", {}), ("Agrave", {"xOffset": "640"}),
                                               ("Aacute", {"xOffset": "1280"})]),
            "spare": glyph("spare", [[(0, 0), (20, 0), (0, 25)]]),
        }
        if directory == "glyphs.pencil":
            del records["tick"]  # Present only in the other layer.
            records["loopA"] = glyph("loopA", components=[("loopB", {})])
            records["loopB"] = glyph("loopB", components=[("loopA", {})])
        mapping = {name: f"drawing{index:02d}.glif" for index, name in enumerate(records, 1)}
        plist(folder / "contents.plist", mapping)
        for name, data in records.items():
            (folder / mapping[name]).write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_ufo", type=Path)
    create(parser.parse_args().new_ufo)
