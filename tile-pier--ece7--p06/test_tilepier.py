import hashlib
import itertools
import json
import math
from pathlib import Path
import random
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from geometry import Window, bounds, windows
from tilepier import process

DEMO = Path(__file__).parent / "examples" / "dateline.mbtiles"


def contents(rect):
    return set(itertools.product(range(rect.x0, rect.x1 + 1), range(rect.y0, rect.y1 + 1)))


class GeometryTests(unittest.TestCase):
    def test_every_subsequence_matches_brute_force(self):
        for width, height in itertools.product(range(1, 7), repeat=2):
            area = Window(3, width + 2, 5, height + 4)
            coords = sorted(contents(area), key=lambda xy: (xy[0], -xy[1]))
            for a in range(area.size + 1):
                for b in range(a, area.size + 1):
                    rects = list(area.gap(a, b))
                    flat = [xy for r in rects for xy in contents(r)]
                    self.assertEqual(set(flat), set(coords[a:b]))
                    self.assertEqual(len(flat), b - a)
                    self.assertLessEqual(len(rects), 3)

    def test_projected_bounds_round_trip(self):
        rng = random.Random(604)
        for z in (0, 1, 2, 8, 16, 30):
            for _ in range(150):
                x, y = (rng.randrange(1 << z) for _ in range(2))
                self.assertEqual(windows(z, bounds(z, x, x, y, y)), [Window(x, x, y, y)])

    def test_subpixel_at_meridian(self):
        west = math.nextafter(0, -math.inf)
        self.assertEqual(windows(1, (west, 0, 0, 1)), [Window(0, 0, 0, 0)])

    def test_dateline_and_polar_cases(self):
        self.assertEqual(windows(0, (170, -90, -170, 90)), [Window(0, 0, 0, 0)])
        self.assertEqual(windows(2, (180, -90, -170, 90)), [Window(0, 0, 0, 3)])
        for box in [(180, 0, -180, 4), (1, 86, 3, 89), (1, 8, 1, 9),
                    (float("nan"), -3, 1, 4), (-180, -91, 180, 91)]:
            with self.assertRaises(ValueError):
                windows(1, box)


class EndToEnd(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "demo #1?.mbtiles"
        shutil.copyfile(DEMO, self.source)
        self.out = self.root / "report"
        self.box = [170, -10, -170, 10]

    def records(self, name):
        return [json.loads(row) for row in (self.out / name).read_text().splitlines()]

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("tilepier.py")),
                               *map(str, args)], capture_output=True, text=True, timeout=10)

    def test_cli_extract_reopen_every_byte(self):
        original = self.source.read_bytes()
        result = self.cli("extract", self.source, self.out, "-z", "2", "-z", "3",
                          "--bbox", *self.box, "--require-complete")
        self.assertEqual(result.returncode, 3, result.stderr)
        report = json.loads((self.out / "summary.json").read_text())
        self.assertEqual([(r["expected"], r["present"], r["missing"]) for r in report["levels"]],
                         [(4, 3, 1), (4, 4, 0)])
        self.assertEqual(report["metadata"]["attribution"], "Original synthetic grid by Tile Pier")
        self.assertEqual([(r["z"], r["x0"], r["x1"], r["y0"], r["y1"])
                          for r in self.records("missing.jsonl")], [(2, 3, 3, 2, 2)])
        db = sqlite3.connect(self.source)
        self.addCleanup(db.close)
        for row in self.records("present.jsonl"):
            z, x, y = (row[key] for key in ("z", "x", "y"))
            data = db.execute("SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=?",
                              (z, x, (1 << z) - 1 - y)).fetchone()[0]
            emitted = (self.out / row["path"]).read_bytes()
            self.assertEqual(emitted, data)
            self.assertEqual(hashlib.sha256(data).hexdigest(), row["sha256"])
        self.assertEqual(original, self.source.read_bytes())
        self.assertEqual(self.cli("extract", self.source, self.out, "-z", 1).returncode, 2)
        self.assertEqual(len(self.records("present.jsonl")), 7)

    def test_empty_sparse_level(self):
        result = self.cli("audit", self.source, self.out, "-z", "30")
        self.assertEqual(result.returncode, 0, result.stderr)
        missing, = self.records("missing.jsonl")
        self.assertEqual(missing["tiles"], 1 << 60)
        self.assertFalse((self.out / "tiles").exists())

    def test_normalized_view_and_missing_format(self):
        with sqlite3.connect(self.source) as db:
            db.executescript("""ALTER TABLE tiles RENAME TO raw;
            CREATE VIEW tiles AS SELECT * FROM raw;
            DELETE FROM metadata WHERE name IN ('name','format');""")
        process(self.source, self.out, [3], self.box, True)
        self.assertTrue(all(r["path"].endswith(".png") for r in self.records("present.jsonl")))

    def test_duplicate_and_invalid_payload_cleanup(self):
        for bad_sql in ["INSERT INTO tiles SELECT * FROM tiles WHERE zoom_level=2",
                        "UPDATE tiles SET tile_data=x'' WHERE zoom_level=2"]:
            shutil.copyfile(DEMO, self.source)
            with sqlite3.connect(self.source) as db:
                db.execute("DROP INDEX tile_index")
                db.execute(bad_sql)
            with self.assertRaises(ValueError):
                process(self.source, self.out, [2], self.box, True)
            self.assertFalse(self.out.exists())

    def test_cli_invalid_zooms_missing_source_and_empty_destination(self):
        for src, z in [(self.source, -1), (self.source, 31), (self.root / "missing", 2)]:
            self.assertEqual(self.cli("audit", src, self.out, "-z", z).returncode, 2)
            self.assertFalse(self.out.exists())
        self.out.mkdir()
        self.assertEqual(self.cli("extract", self.source, self.out, "-z", 3).returncode, 2)
        self.assertEqual(list(self.out.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
