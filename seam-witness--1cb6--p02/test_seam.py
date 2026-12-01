"""Independently enumerate seams and post-removal neighbor pairs."""
import itertools
import random
import tempfile
import unittest
from pathlib import Path

from experiment import run
from seam import carve, fixture, metrics, seam_path


def joined_cost(image, path):
    sources = [[(y, x) for x in range(len(row)) if x != path[y]] for y, row in enumerate(image)]
    cost = 0
    for y, row in enumerate(sources):
        for x, (source_y, source_x) in enumerate(row):
            neighbors = ([row[x - 1]] if x else []) + ([sources[y - 1][x]] if y else [])
            for ny, nx in neighbors:
                if abs(source_y - ny) + abs(source_x - nx) != 1:
                    cost += abs(image[source_y][source_x] - image[ny][nx])
    return cost


def grad_cost(image, path):
    h = len(image)
    return sum(abs(image[y][x - 1] - image[y][x + 1]) +
               abs(image[max(0, y - 1)][x] - image[min(y + 1, h - 1)][x])
               for y, x in enumerate(path))


class SeamChecks(unittest.TestCase):
    def test_against_exhaustive_oracle(self):
        randomizer = random.Random(20261201)
        for h, w in [(4, 5), (3, 6), (1, 3), (3, 3)]:
            paths = [p for p in itertools.product(range(1, w - 1), repeat=h)
                     if all(abs(a - b) <= 1 for a, b in zip(p, p[1:]))]
            for _ in range(5):
                image = [[randomizer.randrange(256) for _ in range(w)] for _ in range(h)]
                for method, cost in (("backward", grad_cost), ("forward", joined_cost)):
                    path, observed = seam_path(image, method)
                    self.assertIn(tuple(path), paths)
                    self.assertEqual(observed, cost(image, path))
                    self.assertEqual(observed, min(cost(image, p) for p in paths))

    def test_witness(self):
        image, mask = fixture("stroke", 0)
        for method, kept in (("backward", 24), ("forward", 0)):
            result = carve(image, method, 1)
            self.assertEqual(metrics(result, mask)["feature_kept"], kept)
            self.assertEqual(result.image, [[image[y][x] for x in row]
                                            for y, row in enumerate(result.sources)])

    def test_rebuild_and_cardinality(self):
        with tempfile.TemporaryDirectory() as path:
            summary = run(Path(path))
            self.assertEqual(summary["n_primary"], 12)
            self.assertTrue(summary["witness_met"])
            self.assertEqual(len((Path(path) / "measurements.csv").read_text().splitlines()), 27)
        image, _ = fixture("tiles", 2)
        result = carve(image, "forward", 8)
        for y, sources in enumerate(result.sources):
            self.assertEqual(len(sources), 24)
            removed = {path[y] for path in result.seams}
            self.assertEqual(set(sources) | removed, set(range(32)))
            self.assertFalse(set(sources) & removed)
            self.assertEqual((sources[0], sources[-1]), (0, 31))


if __name__ == "__main__":
    unittest.main()
