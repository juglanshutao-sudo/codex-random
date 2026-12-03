import copy
import unittest
from xml.etree import ElementTree as ET

import glifmatch as gm


def glyph(rings, name="fixture"):
    root = ET.Element("glyph", name=name, format="2")
    ET.SubElement(root, "advance", width="600")
    outline = ET.SubElement(root, "outline")
    for ring in rings:
        contour = ET.SubElement(outline, "contour")
        for x, y, kind in ring:
            point = ET.SubElement(contour, "point", x=str(x), y=str(y))
            if kind:
                point.set("type", kind)
    return ET.tostring(root)


def polygon(x, y, w=50):
    return [(x, y, "line"), (x+w, y, "line"), (x+w, y+60, "line"), (x+5, y+65, "line")]


class AlignmentTests(unittest.TestCase):
    def test_permutation_and_start(self):
        a, b = polygon(0, 0), polygon(150, 100, 80)
        report = gm.analyze(glyph([a, b]), glyph([b[1:]+b[:1], a[2:]+a[:2]]))
        self.assertEqual(report["status"], "ready")
        rows = gm.resolve(report, [])
        self.assertEqual(rows, [(1, 2), (0, 3)])

    def test_duplicate_contours_require_choice(self):
        square = polygon(0, 0)
        report = gm.analyze(glyph([square, square]), glyph([square, square]))
        self.assertEqual(report["status"], "ambiguous")
        self.assertEqual(len(report["rows"][0]["choices"]), 2)
        with self.assertRaises(ValueError):
            gm.resolve(report, [])
        self.assertEqual(gm.resolve(report, ["0:1:0", "1:0:0"]), [(1, 0), (0, 0)])
        with self.assertRaises(ValueError):
            gm.resolve(report, ["0:0:0", "1:0:0"])

    def test_incompatible_count_and_direction(self):
        ring = polygon(0, 0)
        for alt in (ring[:3], list(reversed(ring))):
            self.assertEqual(gm.analyze(glyph([ring]), glyph([alt]))["status"], "incompatible")

    def test_curve_metadata_and_midpoint(self):
        ring = [(0, 0, "line"), (30, 0, None), (50, 3, None), (50, 40, "curve"), (0, 40, "line")]
        target = [(x+20, y+12, k) for x, y, k in ring]
        a, b = glyph([ring]), glyph([target[2:]+target[:2]])
        root = ET.fromstring(b)
        root.find("outline/contour/point").set("identifier", "handle")
        ET.SubElement(root, "anchor", name="top", x="20", y="40")
        b = ET.tostring(root)
        report = gm.analyze(a, b)
        fixed, middle, svg = gm.render(a, b, gm.resolve(report, []), .5)
        self.assertEqual(ET.fromstring(fixed).find("anchor").get("name"), "top")
        self.assertEqual(ET.fromstring(fixed).findall(".//point")[2].get("identifier"), "handle")
        self.assertEqual([(float(p.get("x")), float(p.get("y"))) for p in ET.fromstring(middle).findall(".//point")],
                         [(x+10,y+6) for x,y,_ in ring])
        self.assertIn("C", ET.fromstring(svg).find("{*}g/{*}path").get("d"))

    def test_composite_and_open_paths(self):
        composite = b'<glyph name="fixture" format="2"><outline><component base="B"/></outline></glyph>'
        op = glyph([[(0, 0, "move"), (0, 20, "line")]])
        for raw in (composite, op):
            with self.assertRaises(ValueError):
                gm.analyze(raw, raw)


if __name__ == "__main__":
    unittest.main()
