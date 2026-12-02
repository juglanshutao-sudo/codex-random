import csv
from pathlib import Path
import unittest

from report import validate


class ReportValidation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with Path(__file__).with_name("evidence").joinpath("cells.csv").open(newline="") as f:
            cls.rows = list(csv.DictReader(f))

    def test_full_grid_in_arbitrary_order(self):
        validate(list(reversed(self.rows)))

    def test_missing_duplicate_unexpected(self):
        missing_seed = [c for c in self.rows if c["seed"] != "71"]
        for cells in (missing_seed, self.rows[:-1] + self.rows[:1],
                      [dict(self.rows[0], page_ids="64")] + self.rows[1:]):
            with self.subTest(count=len(cells)), self.assertRaises(ValueError):
                validate(cells)

    def test_inconsistent_metadata(self):
        for field, value in [("queries_checked", "0"), ("id_hash", "f" * 16),
                             ("header_and_directory", "0"), ("payload_bytes", "-1"),
                             ("anchored_p95", "123456"), ("uniform_p95", "twelve")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate([dict(self.rows[0], **{field: value})] + self.rows[1:])


if __name__ == "__main__":
    unittest.main()
