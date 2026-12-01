import unittest
from fractions import Fraction
from area import measure


class SquareDiagnostics(unittest.TestCase):
    def test_product_loss_precedes_input_loss(self):
        unit = [(0, 0), (1, 0), (1, 1), (0, 1)]
        first = {row["method"]: row for row in measure(unit, 2**30)}
        self.assertEqual(first["world_plain"]["returned_m2"], 0)
        self.assertEqual(first["world_fsum"]["returned_m2"], 0)
        self.assertEqual(first["local_plain"]["returned_m2"], 1)
        self.assertEqual(first["local_fsum"]["input_delta_m2"], 0)
        for row in measure(unit, 2**53):
            self.assertEqual(row["represented_m2"], 0)
            self.assertEqual(row["input_delta_m2"], Fraction(-1))
            self.assertEqual(row["arithmetic_delta_m2"], 0)


class Suite(unittest.TestCase):
    def test_full_factorial_and_oracles(self):
        from study import suite_rows
        rows = list(suite_rows())
        self.assertEqual(len(rows), 352)
        keyed = {(r["shape"], r["offset_m"], r["direction"], r["method"]): r for r in rows}
        self.assertEqual(len(keyed), len(rows))
        expected = {"unit": 1, "elbow": 20, "needle": Fraction(1, 2), "strip": 2**56 + 16}
        for (shape, offset, direction, method), row in keyed.items():
            self.assertEqual(row["ideal_m2"], expected[shape] * (1 if direction == "ccw" else -1))
            self.assertEqual(row["input_delta_m2"] + row["arithmetic_delta_m2"], row["total_delta_m2"])
            if direction == "ccw":
                self.assertEqual(row["represented_m2"], -keyed[shape, offset, "cw", method]["represented_m2"])

    def test_different_failures_with_exact_inputs(self):
        from study import suite_rows
        probe = {(r["shape"], r["method"]): r for r in suite_rows()
                 if r["offset_m"] == 0 and r["direction"] == "ccw"}
        self.assertEqual(probe["needle", "local_fsum"]["arithmetic_delta_m2"], Fraction(-1, 2))
        self.assertEqual(probe["strip", "world_plain"]["arithmetic_delta_m2"], -16)
        self.assertEqual(probe["strip", "world_fsum"]["arithmetic_delta_m2"], 0)

    def test_each_independent_rounding_stage_closes(self):
        from study import suite_rows
        rows = list(suite_rows())
        phases = ["input_delta_m2", "origin_delta_m2", "determinant_delta_m2",
                  "summation_delta_m2", "halving_delta_m2"]
        for row in rows:
            self.assertEqual(sum(row[k] for k in phases), row["total_delta_m2"])
        needle = next(r for r in rows if r["shape"] == "needle" and r["offset_m"] == 0
                      and r["direction"] == "ccw" and r["method"] == "local_fsum")
        self.assertEqual([needle[k] for k in phases], [0, 0, Fraction(-1, 2), 0, 0])
        strip = next(r for r in rows if r["shape"] == "strip" and r["offset_m"] == 0
                     and r["direction"] == "ccw" and r["method"] == "world_plain")
        self.assertEqual([strip[k] for k in phases], [0, 0, 0, -16, 0])

    def test_rotating_vertices_leaves_both_exact_oracles_invariant(self):
        from study import SHAPES, starting_points
        rows = list(starting_points(SHAPES["strip"], 0))
        self.assertEqual(len(rows), 4 * len(SHAPES["strip"]))
        self.assertEqual({r["represented_m2"] for r in rows}, {2**56 + 16})
        self.assertEqual({r["ideal_m2"] for r in rows}, {2**56 + 16})
        self.assertGreater(len({r["returned_m2"] for r in rows
                                if r["method"] == "world_plain"}), 1)

    def test_global_overflow_still_returns_both_local_methods(self):
        length = 2**460
        ring = [(0, 0), (length, 0), (length, length), (0, length)]
        rows = list(measure(ring, 2**512))
        self.assertEqual([r["status"] for r in rows],
                         ["determinant_overflow"] * 2 + ["ok"] * 2)
        self.assertEqual([r["returned_m2"] for r in rows], [None, None, 2**920, 2**920])

    def test_custom_decimal_and_fraction_are_preserved(self):
        from study import parse_ring
        ring = parse_ring('[[0,0],[0.1,0],[0,"1/3"]]')
        row = next(measure(ring, Fraction(1, 7)))
        self.assertEqual(row["ideal_m2"], Fraction(1, 60))

    def test_invalid_coordinates(self):
        from study import parse_ring
        for source in ("{}", "[[true, 0],[0,1],[1,0]]", "[[0,0],[0,1]]",
                       "[[0,0],[NaN,1],[1,0]]", '[[0,0],[1,"1/0"],[1,0]]'):
            with self.subTest(source=source), self.assertRaises(ValueError):
                parse_ring(source)
