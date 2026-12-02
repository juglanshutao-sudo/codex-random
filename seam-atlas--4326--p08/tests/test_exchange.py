import io
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from seam_atlas import convert, read_json, split_line, write_json

ROOT = Path(__file__).resolve().parents[1]


class ExchangeTests(unittest.TestCase):
    def test_original_observations_and_properties(self):
        with (ROOT / "fixtures/kilo.geojson").open() as fp:
            source = read_json(fp)
        output, report = convert(source)
        a, b = source["features"][0], output["features"][0]
        self.assertEqual(b["properties"], a["properties"])
        self.assertEqual(b["id"], a["id"])
        self.assertEqual(report["cut_count"], 1)
        self.assertEqual(report["cuts"][0]["edge"], 1)
        self.assertAlmostEqual(float(report["cuts"][0]["depart"][1]), 23.33076923076923)
        self.assertEqual(convert(output)[0], output)
        self.assertEqual(convert(output)[1]["cut_count"], 0)

    def test_collections_and_numeric_fidelity(self):
        raw = '{"type":"Feature","id":9007199254740995,"properties":{"v":0.1234567890123456789012345678901},"geometry":{"type":"GeometryCollection","geometries":[{"type":"MultiLineString","coordinates":[[[0,0],[2,2]],[[179,2],[-179,6]]]}]}}'
        source = read_json(io.StringIO(raw))
        out, report = convert(source)
        self.assertEqual(report["cuts"][0]["path"], "/geometry/geometries/0/coordinates/1")
        self.assertEqual(report["output_parts"], 3)
        buf = io.StringIO()
        write_json(out, buf)
        self.assertIn("0.1234567890123456789012345678901", buf.getvalue())
        self.assertEqual(read_json(io.StringIO(buf.getvalue()))["id"], 9007199254740995)
        null = dict(type="Feature", properties=None, geometry=None)
        self.assertEqual(convert(null)[0], null)

    def test_reject_bad_inputs(self):
        for geometry in [
            {"type": "Point", "coordinates": [0, 0]}, {"type": "LineString", "coordinates": [[0, 0]]},
            {"type": "LineString", "coordinates": [[0, 91], [0, 0]]},
            {"type": "LineString", "coordinates": [[0, 1], [0, 0, 2]]},
            {"type": "LineString", "coordinates": [[False, 0], [1, 1]]},
            {"type": "FeatureCollection", "features": [{"type": "LineString"}]},
            {"type": "Feature", "geometry": None}, {"type": "GeometryCollection", "geometries": None},
        ]:
            with self.subTest(geometry=geometry), self.assertRaises(ValueError):
                convert(geometry)

    def test_reconstruction(self):
        rng = random.Random(7946)
        pool = [-180, -179, -90, 0, 90, 179, 180]
        for _ in range(500):
            line = [[rng.choice(pool), i, i * 10] for i in range(14)]
            parts, cuts = split_line(line, "")
            self.assertEqual(len(parts), len(cuts) + 1)
            self.assertTrue(all(len(p) >= 2 for p in parts))
            shift = 0
            lifted = []
            for j, part in enumerate(parts):
                if j:
                    shift = lifted[-1][0] - part[0][0]
                    self.assertEqual(part[0][1:], parts[j - 1][-1][1:])
                self.assertTrue(all(abs(a[0] - b[0]) <= 180 for a, b in zip(part, part[1:])))
                lifted.extend([[p[0] + shift, *p[1:]] for p in part[j > 0:]])
            # The source latitude provides an independent monotonic path parameter.
            original = [p for p in lifted if float(p[1]).is_integer()]
            self.assertEqual(len(original), len(line))
            for p, q in zip(original, line):
                self.assertEqual((p[0] - q[0]) % 360, 0)
                self.assertEqual(p[1:], q[1:])
            for a, b, p, q in zip(original, original[1:], line, line[1:]):
                delta = q[0] - p[0]
                step = delta - 360 if delta > 180 else delta + 360 if delta < -180 else delta
                self.assertEqual(b[0] - a[0], step)
            for p in lifted:
                idx = int(p[1])
                t = float(p[1]) - idx
                if t:
                    a, b = original[idx:idx + 2]
                    self.assertAlmostEqual(p[0], a[0] + t * (b[0] - a[0]))
                    self.assertAlmostEqual(float(p[2]), float(p[1]) * 10)

    def test_bundle_publish_and_reject(self):
        command = [sys.executable, "-B", str(ROOT / "seam_atlas.py"), "-"]
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "bundle"
            def run(doc):
                return subprocess.run([*command, str(dest)], input=doc, capture_output=True, text=True)
            for bad in ['{"type":"Point"}', '{"type":"Feature","geometry":null,"geometry":null}', 'NaN', '{']:
                self.assertEqual(run(bad).returncode, 2)
                self.assertFalse(dest.exists())
            data = (ROOT / "fixtures/kilo.geojson").read_text()
            self.assertEqual(run(data).returncode, 0)
            old = (dest / "geometry.geojson").read_bytes()
            self.assertEqual(run(data).returncode, 2)
            self.assertEqual(old, (dest / "geometry.geojson").read_bytes())
            self.assertEqual(json.loads((dest / "cuts.json").read_text())["cut_count"], 1)
