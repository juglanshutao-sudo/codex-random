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


class ReviewRegressions(unittest.TestCase):
    def test_digest_and_version_precede_simulation(self):
        from unittest.mock import patch
        raw = fixture("glider")
        document = report(raw, DEFAULTS)
        with patch("orbit.classify", side_effect=AssertionError("unexpected simulation")):
            with self.assertRaisesRegex(ValueError, "digest"):
                verify(raw + b"\n", document)
            with self.assertRaisesRegex(ValueError, "format"):
                verify(raw, document | {"format":"life-orbit/2"})

    def test_indent_column(self):
        with self.assertRaisesRegex(ValueError, "line 2, column 5"):
            decode(b"x=3,y=1\n   bx!", 2)

    def test_header_numeric_value(self):
        self.assertEqual(decode(b"x=00000000001,y=1\no!", 1).cells, {(0, 0)})


class Sample(unittest.TestCase):
    def test_all_phases_and_transients(self):
        from dense_oracle import Frame
        from orbit import sample_verified
        for name in ("glider", "blinker", "single", "empty", "block-and-speck", "lwss", "ten-cell-line"):
            raw = fixture(name)
            document = report(raw, DEFAULTS)
            result = verify(raw, document)
            frame = Frame.from_cells(decode(raw, 20).cells)
            for t in range(28):
                with self.subTest(name=name, generation=t):
                    points = sample_verified(raw, document, result, t)["cells"]
                    self.assertEqual({tuple(p) for p in points}, frame.cells())
                frame = frame.advance()

    def test_large_target_and_unproved(self):
        from orbit import sample_verified
        raw = fixture("glider")
        document = report(raw, DEFAULTS)
        big = 10**18
        sample = sample_verified(raw, document, verify(raw, document), big)
        self.assertEqual(sample["cells"], sorted([x + big//4, y + big//4] for x, y in decode(raw, 5).cells))
        with self.assertRaises(ValueError):
            sample_verified(raw, document, document["result"], big+1)
        unknown = report(raw, DEFAULTS | {"generations": 3})
        with self.assertRaisesRegex(ValueError, "requires"):
            sample_verified(raw, unknown, verify(raw, unknown), 4)

    def test_legacy_conway_rule(self):
        cells = decode(b"x=2,y=1,rule=23/3\n2o!", 2).cells
        self.assertEqual(cells, {(0, 0), (1, 0)})
        with self.assertRaises(ValueError):
            decode(b"x=2,y=1,rule=23/36\n2o!", 2)
