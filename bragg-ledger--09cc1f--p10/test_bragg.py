import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from fractions import Fraction as Q
from pathlib import Path

from bragg import Cell, main, record
from experiment import expanded_oracle

HERE = Path(__file__).resolve().parent


class ModelTests(unittest.TestCase):
    def test_handles_negative_and_wrapped_coordinates(self):
        cell = Cell.from_json({"lattice":"P","basis":[{"xyz":["-1/4","5/4",0],"weight":"-2/7"}]})
        self.assertEqual(cell.sites, (((3, 1, 0), Q(-2, 7)),))
        for h in (-10**70-3, 1, 5):
            row = record(cell, (h, 0, 0), Q(0))
            self.assertEqual((row["F_re"], row["F_im"]), (0, Q(2, 7)))
            self.assertEqual(row["relative"], 1)

    def test_centers_and_basis_can_both_vanish(self):
        c = Cell("I", (((0,0,0), Q(1)), ((2,0,0), Q(1))))
        row = record(c, (1,0,0), Q(0))
        self.assertEqual(row["category"], "lattice-zero")
        self.assertEqual((row["basis_re"], row["basis_im"]), (0,0))

    def test_zero_forward_scattering_with_signed_sites(self):
        c = Cell("P", (((0,0,0), Q(1)), ((2,0,0), Q(-1))))
        self.assertEqual(record(c, (0,0,0), Q(0))["relative"], 0)
        self.assertEqual(record(c, (1,0,0), Q(1))["relative"], 1)

    def test_nonzero_extreme_weights(self):
        w = Q(10)**400
        for weight in (w, 1/w):
            c = Cell("P", (((0,0,0), weight),))
            row = record(c, (1,0,0), Q(1))
            self.assertEqual(row["relative"], 1)
            self.assertEqual(row["direct_relative"], 1.)
            self.assertEqual(expanded_oracle(c, (-1,2,3)), (weight, 0))

    def test_invalid_models(self):
        for lattice, xyz, w in (("X",[0,0,0],1), ("I",[0,"1/3",0],1),
                                ("P",[0,0,0],True), ("F",[0,0,0],0),
                                ("I",[0,0,0],0.4), ("I",[0,0],1)):
            with self.subTest(lattice=lattice, xyz=xyz, w=w), self.assertRaises(ValueError):
                Cell.from_json({"lattice":lattice,"basis":[{"xyz":xyz,"weight":w}]})

    def test_cli_override_and_scan(self):
        path = str(HERE/"examples/binary.json")
        stream = io.StringIO()
        with redirect_stdout(stream):
            main(["inspect", path, "-1", "0", "0", "--weight", "2=1001/1000"])
        self.assertIn("1/4004001", stream.getvalue())
        stream = io.StringIO()
        with redirect_stdout(stream):
            main(["scan", path, "--limit", "2"])
        self.assertEqual(len(stream.getvalue().splitlines()), 125)

    def test_cli_errors(self):
        path = str(HERE/"examples/body.json")
        for options in (["--limit","0"], ["--threshold","-1"], ["--weight","2=3"],
                        ["--weight","0=3"], ["--weight","1=0"], ["--weight","1=1/0"]):
            with self.subTest(options=options), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                main(["scan",path]+options)
            self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
