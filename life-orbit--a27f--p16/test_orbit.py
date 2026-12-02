import unittest

from engine import canonical, evolve


class Kernel(unittest.TestCase):
    def test_glider_returns_only_after_four_steps(self):
        seed = {(1, 0), (2, 1), (0, 2), (1, 2), (2, 2)}
        cells = seed.copy()
        phases = []
        for _ in range(4):
            phases.append(canonical(cells)[0])
            cells = evolve(cells)
        self.assertEqual(len(set(phases)), 4)
        self.assertEqual(cells, {(x + 1, y + 1) for x, y in seed})
        self.assertEqual(canonical(seed)[0], canonical(cells)[0])

    def test_blinker_requires_negative_coordinates(self):
        self.assertEqual(evolve({(0, 0), (1, 0), (2, 0)}), {(1, -1), (1, 0), (1, 1)})

from pathlib import Path
import copy

from orbit import DEFAULTS, report, verify
from rle import decode


def fixture(name):
    return Path(__file__).with_name("examples").joinpath(name + ".rle").read_bytes()


def observed(name, **limits):
    return report(fixture(name), DEFAULTS | limits)["result"]


class Orbit(unittest.TestCase):
    def test_patterns(self):
        expected = [("block", "still_life", 0, 1), ("blinker", "oscillator", 0, 2),
                    ("glider", "spaceship", 0, 4), ("block-and-speck", "still_life", 1, 1)]
        for name, kind, first, period in expected:
            with self.subTest(name=name):
                result = observed(name)
                self.assertEqual((result["classification"], result["first_generation"], result["period"]),
                                 (kind, first, period))
        for name, generation in (("empty", 0), ("single", 1)):
            result = observed(name)
            self.assertEqual((result["classification"], result["generation"]), ("extinct", generation))

    def test_exact_end_boundaries(self):
        self.assertEqual(observed("glider", generations=4, history=20)["displacement"], [1, 1])
        for budgets, reason, generation in [({"generations":3}, "generations", 3),
                                            ({"history":19}, "history", 3),
                                            ({"cells":4}, "cells", 0)]:
            result = observed("glider", **budgets)
            self.assertEqual((result["classification"], result["reason"], result["generation"]),
                             ("unknown", reason, generation))
        self.assertEqual(observed("r-pentomino", cells=5)["generation"], 1)
        self.assertEqual(observed("empty", cells=0, history=0, generations=0)["classification"], "extinct")

    def test_exact_pairs_and_source_binding(self):
        raw = fixture("glider")
        document = report(raw, DEFAULTS)
        result = verify(raw, document)
        self.assertEqual([[x+1,y+1] for x,y in result["first_cells"]], result["end_cells"])
        for key, replacement in [("first_generation", 1),("period", 8),("end_cells", []),
                                 ("generation", 4.0),("classification", "oscillator")]:
            modified = copy.deepcopy(document)
            modified["result"][key] = replacement
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify(raw, modified)
        with self.assertRaises(ValueError):
            verify(raw + b"\n", document)


class Reader(unittest.TestCase):
    def test_sparse_and_over_budget(self):
        huge = b"x=1000000000, y=1000000000\n999999999$999999999bo!"
        self.assertEqual(decode(huge, 1).cells, {(999999999, 999999999)})
        full = b"x=1000000000,y=1\n1000000000o!"
        self.assertEqual(report(full, DEFAULTS)["result"]["population"], 1_000_000_000)
        with self.assertRaises(ValueError):
            decode(full + b"?", 0)

    def test_strict_errors(self):
        tests = [b"x=2,y=1\n3b!", b"x=2,y=1\n2$!", b"x=1,y=1\n$o!", b"x=2,y=1\n0o!",
                 b"x=2,y=1\n02o!", b"x=2,y=1\n2 o!", b"x=2,y=1\n2\no!", b"x=1,y=1\no",
                 b"x=1,y=1\n2!", b"x=1,y=1\no!o", b"x=1,y=1,rule=B36/S23\no!",
                 b"#CXRLE Pos=0,0\nx=1,y=1\no!", b"x=1,y=1\nA!", b"x=1,y=1\n!!",
                 b"x=1000000001,y=1\n!", b"x=2,y=1\n!\x00"]
        for raw in tests:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                decode(raw, 20)

    def test_blank_rows_and_comments(self):
        raw = b"#N two cells\r\nx = 3, y = 6, rule=b3/s23\r\n$bo3$\r\n#C gap\r\n2bo2$!\n"
        self.assertEqual(decode(raw, 2).cells, {(1,1),(2,4)})
