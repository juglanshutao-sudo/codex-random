from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from report import summarize, write_csv
from study import Cell, grid, observable_matrix, trial, truths


class RecordIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cell = grid()[46]
        cls.rows = [r for j in range(40) for r in trial(cls.cell, j, 20261202, defense=0)]

    def test_shuffled_csv_is_identical(self):
        expected = summarize([self.cell], self.rows, 0)
        reordered = sorted(self.rows, key=lambda r: -r["rep"] if r["arm"] == "defense" else r["rep"])
        # CSV-loaded rows use string identifiers.
        actual = summarize([self.cell], [{k: str(v) for k, v in r.items()} for r in reordered], 0)
        with TemporaryDirectory() as folder:
            before, after = (Path(folder) / name for name in ("before.csv", "after.csv"))
            for x, y in zip(expected, actual):
                write_csv(before, x)
                write_csv(after, y)
                self.assertEqual(before.read_bytes(), after.read_bytes())
        self.assertTrue(all(r["only_base"] == r["only_defense"] == 0 for r in actual[1]))

    def test_duplicate_and_missing_are_rejected(self):
        for rows, err in ((self.rows + self.rows[:1], "duplicate"),
                          (self.rows[1:], "missing"),
                          (self.rows[:-3], "missing"),
                          (self.rows + [dict(self.rows[0], rep=44)], "unexpected"),
                          (self.rows + [dict(self.rows[0], arm="other")], "unexpected")):
            with self.subTest(error=err), self.assertRaisesRegex(ValueError, err):
                summarize([self.cell], rows, 0, expected_reps=40)

    def test_entire_missing_cell_rejected(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            summarize([self.cell, grid()[0]], self.rows, 0, expected_reps=40)

    def test_tiny_d_rejected_without_traceback(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "trial"
            for value in ("1e-200", "1e-160", "0.00099"):
                p = subprocess.run([sys.executable, "run.py", "--d", value, "--reps", "1",
                                    "--out", str(out)], capture_output=True, text=True)
                self.assertEqual(p.returncode, 2)
                self.assertIn("0.001 <= d <= 100", p.stderr)
                self.assertNotIn("Traceback", p.stderr)
                self.assertFalse(out.exists())

    def test_boundary_cosine_and_truth(self):
        for d in (.001, 100.):
            cell = Cell(7, "boundary", d, .35, .01, 32)
            x = np.array([-10.1234567, -.2, 0., .171234567, 23.111234])
            extended = x.astype(np.longdouble)
            ref = .5 + .5 * np.cos(2 * np.arccos(np.longdouble(-1)) * extended / d)
            np.testing.assert_allclose(observable_matrix(x,d)[1], ref, rtol=0, atol=2e-11)
            self.assertTrue(all(np.isfinite(truths(cell))))
            self.assertTrue(all(np.isfinite(r["raw_smooth"]) for r in trial(cell, 0, 37)))

if __name__ == "__main__":
    unittest.main()
