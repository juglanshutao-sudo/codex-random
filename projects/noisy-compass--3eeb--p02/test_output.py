import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from allocation import allocations, enumerate_risk, schedule_risk
from output import new_run


class RunTests(unittest.TestCase):
    def test_atomic_publication_and_refusal_to_overwrite(self):
        with tempfile.TemporaryDirectory() as parent:
            path = Path(parent) / "run"
            with self.assertRaises(RuntimeError):
                with new_run(path) as stage:
                    (stage / "partial").write_text("one")
                    raise RuntimeError()
            self.assertFalse(path.exists())
            with new_run(path) as stage:
                (stage / "complete").write_text("ok")
            with self.assertRaises(FileExistsError):
                with new_run(path):
                    self.fail("entered occupied destination")
            self.assertEqual("ok", (path / "complete").read_text())

    def test_analytic_risk_against_exhaustive_reference(self):
        for p in (Fraction(0), Fraction(1, 10), Fraction(1, 4), Fraction(1, 2)):
            for schedule in allocations(9, 3):
                self.assertEqual(enumerate_risk(schedule, p), schedule_risk(schedule, p))
