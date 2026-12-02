import itertools
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from span_foundry import RegionError, evaluate

ROOT = Path(__file__).resolve().parents[1]
OPS = {"union": set.union, "intersection": set.intersection, "difference": set.difference,
       "xor": set.symmetric_difference}


def raster(doc):
    if "raw_bands" in doc:
        return {(x, y) for y0, y1, spans in doc["raw_bands"] for lo, hi in spans
                for x in range(lo, hi) for y in range(y0, y1)}
    if "rects" in doc:
        return {(x, y) for x0, y0, x1, y1 in doc["rects"] for x in range(x0, x1) for y in range(y0, y1)}
    a, b = map(raster, doc["args"])
    return OPS[doc["op"]](a, b)


def check_dense(case, doc):
    cells = raster(doc)
    result = evaluate(doc)
    expected_perimeter = sum(p not in cells for x, y in cells
                             for p in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))
    case.assertEqual(result["area"], len(cells))
    case.assertEqual(result["perimeter"], expected_perimeter)
    actual = set()
    last_end, last_spans = None, None
    for y0, y1, spans in result["bands"]:
        case.assertLess(y0, y1)
        if last_end is not None:
            case.assertLessEqual(last_end, y0)
            case.assertFalse(last_end == y0 and last_spans == spans)
        case.assertTrue(spans)
        right = None
        for lo, hi in spans:
            case.assertLess(lo, hi)
            if right is not None:
                case.assertLess(right, lo)
            actual.update((x, y) for x in range(lo, hi) for y in range(y0, y1))
            right = hi
        last_end, last_spans = y1, spans
    case.assertEqual(actual, cells)
    case.assertEqual(evaluate(result), result)


def tree(rng, depth):
    if depth and rng.random() < 0.68:
        return {"op": rng.choice(list(OPS)), "args": [tree(rng, depth - 1), tree(rng, depth - 1)]}
    rects = []
    for _ in range(rng.randrange(6)):
        x0, x1 = sorted(rng.choices(range(-4, 6), k=2))
        y0, y1 = sorted(rng.choices(range(-4, 6), k=2))
        rects.append([x0, y0, x1, y1])
    return {"rects": rects}


class Regions(unittest.TestCase):
    def test_exhaustive_two_by_two(self):
        leaves = [{"rects": [[x, y, x+1, y+1] for i, (x, y) in enumerate(itertools.product(range(2), repeat=2))
                            if mask & (1 << i)]} for mask in range(16)]
        for a, b, op in itertools.product(leaves, leaves, OPS):
            check_dense(self, {"op": op, "args": [a, b]})

    def test_random_nested(self):
        rng = random.Random(62214)
        for _ in range(500):
            doc = tree(rng, 5)
            with self.subTest(doc=doc):
                check_dense(self, doc)

    def test_sparse_hole_and_islands(self):
        n = 10**60
        frame = {"op": "difference", "args": [
            {"rects": [[-n, -n, n, n]]}, {"rects": [[-n+1, -n+1, n-1, n-1]]}]}
        self.assertEqual(evaluate(frame), {
            "area": 8*n - 4, "perimeter": 16*n - 8, "bands": [
                [-n, 1-n, [[-n, n]]], [1-n, n-1, [[-n, 1-n], [n-1, n]]], [n-1, n, [[-n, n]]]]})
        count = 4096
        distant = evaluate({"rects": [[i*n, -i*n, i*n+2, -i*n+3] for i in range(count)]})
        self.assertEqual((distant["area"], distant["perimeter"], len(distant["bands"])),
                         (6*count, 10*count, count))

    def test_contact_holes_and_split(self):
        fixtures = [
            {"rects": [[0,0,3,1], [3,0,5,1], [0,1,5,2], [0,0,3,1]]},
            {"rects": [[0,0,1,1], [1,1,2,2], [0,3,0,9]]},
            {"op": "difference", "args": [{"rects": [[0,0,6,6]]}, {"rects": [[1,1,5,5]]}]},
            {"op": "difference", "args": [{"rects": [[0,0,4,4]]}, {"rects": [[2,-2,3,9]]}]}
        ]
        for doc in fixtures:
            check_dense(self, doc)
        self.assertEqual(evaluate(fixtures[0])["bands"], [[0, 2, [[0, 5]]]])

    def test_indexed_sweep_shared_events_and_revealed_children(self):
        # Simultaneous exchange of equal-width islands must yield different geometry.
        rects = [[0, 0, 1, 10], [2, 10, 3, 20]]
        rects += [[6, i, 8, 32] for i in range(30)] + [[6, 0, 8, 32]] * 25
        check_dense(self, {"rects": rects})
        rng = random.Random(1314)
        # Force many overlapping rectangles and many y levels, and exercise import order.
        for _ in range(80):
            collection = []
            for j in range(55):
                x, y = rng.randrange(-10, 11), rng.randrange(-12, 10)
                collection.append([x, y, x + rng.randrange(1, 8), y + rng.randrange(9, 23)])
            check_dense(self, {"rects": collection})
            raw = [[y, b, [[x, r], [x, r]]] for x, y, r, b in reversed(collection)]
            check_dense(self, {"raw_bands": raw})

    def test_normalization_import_and_strict_storage(self):
        pairs = [[0, 1, [[0, 1], [1, 2]]]]
        stacked = [[0, 1, [[0, 2]]], [1, 2, [[0, 2]]]]
        for bands, expected in ((pairs, [[0, 1, [[0, 2]]]]), (stacked, [[0, 2, [[0, 2]]]])):
            with self.assertRaises(RegionError):
                evaluate({"bands": bands})
            self.assertEqual(evaluate({"raw_bands": bands})["bands"], expected)
        raw = [[2, 3, [[8, 8], [4, 6]]], [-2, 2, [[5, 7], [3, 6], [3, 6]]],
               [1, 4, [[0, 5]]], [2, 2, [[8, 9]]], [0, 1, []]]
        check_dense(self, {"raw_bands": raw})
        for op in OPS:
            check_dense(self, {"op": op, "args": [{"raw_bands": raw}, {"rects": [[3, 0, 9, 2]]}]})
        for bands in ([[2, 1, []]], [[0, 0, [[2, 1]]]], [[0, 1, [[False, 2]]]], [[2, 3, 4]]):
            with self.assertRaises(RegionError):
                evaluate({"raw_bands": bands})

    def test_invalid(self):
        invalid = [{}, {"rects": None}, {"rects": [[True, 0, 1, 2]]}, {"rects": [[2,0,1,2]]},
                   {"rects": [[0,0,1,1.0]]}, {"op": "union", "args": []},
                   {"op": [], "args": [{}, {}]}, {"bands": [[0,1,[[0,1],[1,2]]]]},
                   {"bands": [[0,1,[[0,1]]], [1,2,[[0,1]]]]}, {"bands": [[1,2,[]]]},
                   {"bands": [], "area": True, "perimeter": 0}, {"bands": [], "area": 1, "perimeter": 0},
                   {"rects": [], "junk": 1}]
        for doc in invalid:
            with self.subTest(doc=doc), self.assertRaises(RegionError):
                evaluate(doc)

    def test_cli_roundtrip_and_recovery(self):
        def cli(*args, data=None):
            return subprocess.run([sys.executable, str(ROOT/"span_foundry.py"), *map(str, args)],
                                  input=data, text=True, capture_output=True,
                                  env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / "result.json"
            r = cli(ROOT/"examples"/"repaint.json", "-o", dest)
            self.assertEqual(r.returncode, 0, r.stderr)
            expected = (ROOT/"examples"/"repaint.result.json").read_text()
            self.assertEqual(dest.read_text(), expected)
            self.assertEqual(cli(dest).stdout, expected)
            for data in ('{"rects": [], "rects": []}', '{"', '{"rects":[[4,2,0,2]]}'):
                r = cli("-", "-o", dest, data=data)
                self.assertEqual((r.returncode, r.stdout), (2, ""))
                self.assertTrue(r.stderr)
                self.assertEqual(dest.read_text(), expected)
            self.assertEqual(cli(data=expected).stdout, expected)
            self.assertEqual(cli("/nonexistent/region.json").returncode, 2)

    def test_capture(self):
        path = ROOT / "examples"
        doc = json.loads((path / "toggle.json").read_text())
        check_dense(self, doc)
        self.assertEqual(evaluate(doc), json.loads((path / "toggle.result.json").read_text()))


if __name__ == "__main__":
    unittest.main()
