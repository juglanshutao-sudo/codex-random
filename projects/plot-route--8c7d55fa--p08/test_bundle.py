from contextlib import redirect_stderr, redirect_stdout
import copy
from io import StringIO
import json
import math
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET

from planner import read_job, solve
from plotroute import main
from routebook import load_source, verified
from test_routes import make_doc


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.source, self.bundle = root / "input.json", root / "bundle"
        self.doc = make_doc([[([[4, 6], [4, 3], [5, 8]], False), ([[2, 2], [3, 4]], True)],
                             [([[9, 6], [9, 1]], True)]], [0, 0])
        self.source.write_text(json.dumps(self.doc))
        self.call("plan", self.source, self.bundle)

    @staticmethod
    def call(*args):
        with redirect_stdout(StringIO()) as output, redirect_stderr(StringIO()):
            main(list(map(str, args)))
            return output.getvalue()

    def test_read_svg_as_plotter(self):
        report = json.loads((self.bundle / "route.json").read_text())
        root = ET.parse(self.bundle / "plot.svg").getroot()
        ns = {"s":"http://www.w3.org/2000/svg"}
        groups = root.findall("s:g", ns)
        self.assertEqual(root.attrib["width"], "200mm")
        self.assertEqual(len(groups), len(self.doc["layers"]))
        self.assertEqual(root.attrib["viewBox"], "0 0 200 140")
        sequence = []
        at, travel, ink = self.doc["start_mm"], 0.0, 0.0
        for g, layer in zip(groups, self.doc["layers"]):
            original = {s["id"]: s for s in layer["strokes"]}
            self.assertEqual(g.attrib["stroke"], layer["color"])
            for p in g:
                self.assertEqual(p.tag, "{http://www.w3.org/2000/svg}polyline")
                sid = p.attrib["id"].removeprefix("stroke-")
                stroke = original.pop(sid)
                xy = [list(map(float, s.split(","))) for s in p.attrib["points"].split()]
                legal = [stroke["points"]] if stroke["locked"] else [stroke["points"], stroke["points"][::-1]]
                self.assertIn(xy, legal)
                sequence.append(sid)
                travel += math.dist(at, xy[0])
                ink += sum(math.dist(a,b) for a,b in zip(xy,xy[1:]))
                at = xy[-1]
            self.assertFalse(original)
        travel += math.dist(at, self.doc["finish_mm"])
        self.assertEqual(sequence, [s["stroke"] for s in report["steps"]])
        self.assertAlmostEqual(ink, report["ink_mm"])
        self.assertAlmostEqual(travel, report["optimized_mm"])
        self.assertAlmostEqual(travel, sum(r["pen_up_mm"] for r in report["layer_totals"]) + report["parking"]["pen_up_mm"])

    def test_audit_tampering(self):
        job, digest = load_source(self.source)
        filename = self.bundle / "route.json"
        good = json.loads(filename.read_text())
        for edit in ("reverse-lock", "duplicate", "layer", "metric", "source"):
            bad = copy.deepcopy(good)
            if edit == "reverse-lock":
                next(s for s in bad["steps"] if s["locked"])["reversed"] = True
            elif edit == "duplicate":
                bad["steps"][1] = bad["steps"][0]
            elif edit == "layer":
                bad["steps"].reverse()
            elif edit == "metric":
                bad["optimized_mm"] = 700
            else:
                bad["source_sha256"] = "fake"
            filename.write_text(json.dumps(bad))
            with self.assertRaises(ValueError, msg=edit):
                verified(self.bundle, job, digest)
        filename.write_text(json.dumps(good))
        svg = self.bundle / "plot.svg"
        svg.write_text(svg.read_text().replace('points="', 'points="88,88 ', 1))
        with self.assertRaisesRegex(ValueError, "plot.svg"):
            verified(self.bundle, job, digest)

    def test_duplicate_input_and_reuse(self):
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.call("plan", self.source, self.bundle)
        self.source.write_text('{"x":2,"x":3}')
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            load_source(self.source)

    def test_replay(self):
        self.assertIn("停车", self.call("replay", self.source, self.bundle, "--step", 3, "--points"))
        self.assertIn("精确复算", self.call("audit", self.source, self.bundle))
        with self.assertRaisesRegex(ValueError, "--step"):
            self.call("replay", self.source, self.bundle, "--step", 0)

    def test_zero_travel_and_open_finish(self):
        doc = make_doc([[([[6, 5],[6, 5]], False)]])
        self.source.write_text(json.dumps(doc))
        bundle = self.bundle.parent / "zero"
        self.call("plan", self.source, bundle)
        report = json.loads((bundle / "route.json").read_text())
        self.assertIsNone(report["saved_percent"])
        self.assertIsNone(report["parking"])
        self.assertEqual(report["optimized_mm"], 0)

    def test_limits(self):
        doc = make_doc([[([[3, 2],[2, 7]], False)] * 13])
        job = read_job(doc)
        with self.assertRaisesRegex(ValueError, "budget"):
            solve(job, "exact")
        route, tag = solve(job)
        self.assertEqual((len(route), tag), (13, "quick"))
        doc["layers"][0]["strokes"][1]["id"] = doc["layers"][0]["strokes"][0]["id"]
        with self.assertRaisesRegex(ValueError, "duplicate id"):
            read_job(doc)
