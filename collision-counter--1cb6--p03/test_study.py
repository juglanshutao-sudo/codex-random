import csv
import tempfile
import unittest
from pathlib import Path
from collections import Counter

from audit import audit
from study import FREQUENCIES, ORDERS, Sketch, bucket_map, run, stream


class SketchTests(unittest.TestCase):
    def test_ties_raise_all_minima(self):
        s = Sketch(2, 3, True)
        s.rows = [[4, 0], [1, 0], [1, 0]]
        s.update((0, 0, 0))
        self.assertEqual(s.rows, [[4, 0], [2, 0], [2, 0]])

    def test_no_collision_single_row(self):
        for conservative in (False, True):
            s = Sketch(2, 1, conservative)
            for key in (0, 1, 0):
                s.update((key,))
            self.assertEqual(s.rows, [[2, 1]])

    def test_all_collide(self):
        for conservative in (False, True):
            s = Sketch(1, 3, conservative)
            for _ in range(7):
                s.update((0, 0, 0))
            self.assertEqual(s.query((0, 0, 0)), 7)

    def test_multiset_unchanged(self):
        truth = dict(enumerate(FREQUENCIES))
        for order in ORDERS:
            self.assertEqual(Counter(stream(41001, order)), truth)

    def test_pointwise_bounds_at_every_prefix(self):
        buckets = bucket_map(41002, 4)
        streams = [Sketch(4, 3, c) for c in (False, True)]
        truth = Counter()
        for key in stream(41002, "shuffled")[:100]:
            truth[key] += 1
            for s in streams:
                s.update(buckets[key])
            for seen in truth:
                std, cu = (s.query(buckets[seen]) for s in streams)
                self.assertLessEqual(truth[seen], cu)
                self.assertLessEqual(cu, std)


class EvidenceTests(unittest.TestCase):
    def test_collision_witness_partial_update(self):
        coordinates = [(0, 0), (1, 1), (0, 1)]
        for conservative, expected in ((False, 2), (True, 1)):
            sketch = Sketch(2, 2, conservative)
            for i in (0, 2, 1):
                sketch.update(coordinates[i])
            self.assertEqual(sketch.query(coordinates[2]), expected)

    def test_audit_detects_edited_estimate(self):
        from contextlib import redirect_stdout
        from io import StringIO
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            with redirect_stdout(StringIO()):
                run(32, folder)
            self.assertIn("6144", audit(folder))
            with (folder / "raw.csv").open(newline="") as file:
                data = list(csv.DictReader(file))
            data[0]["conservative"] = str(int(data[0]["conservative"]) + 1)
            with (folder / "raw.csv").open("w", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=data[0])
                writer.writeheader()
                writer.writerows(data)
            with self.assertRaisesRegex(ValueError, "conservative replay"):
                audit(folder)


if __name__ == "__main__":
    unittest.main()
