import unittest
from pathlib import Path

from experiment import read_csv, validate_preregistered


class ReportIntegrityTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).parent / "evidence/run/paired.csv"
        self.rows = read_csv(path)

    def test_complete_grid_in_any_order(self):
        validate_preregistered(reversed(self.rows))

    def test_duplicate_endpoint_forgery(self):
        endpoints = [r for r in self.rows if r["n"] == "4096" and r["shape"] == "dense"
                     and r["draws"] in ("1", "32768") and r["rep"] == "0"]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate_preregistered(endpoints * 5)

    def test_missing_observation(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            validate_preregistered(self.rows[1:])

    def test_invalid_values(self):
        for key, value in (("cdf_ns", "0"), ("alias_ns", "-4"), ("rep", "7"),
                           ("weight_seed", "123"), ("draw_seed", "123"), ("epochs", "0"),
                           ("first", "alias"), ("draws", "9"), ("shape", "other")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_preregistered([dict(self.rows[0], **{key: value}), *self.rows[1:]])
