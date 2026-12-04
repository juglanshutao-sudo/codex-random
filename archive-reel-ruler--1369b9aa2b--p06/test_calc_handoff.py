"""Field-level receipt and destination guarantees; Calc itself is tested by the host replay."""
import csv
from pathlib import Path
import tempfile
import unittest

from calc_handoff import check_returned, publish


class CatalogReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.original = Path(__file__).parent / "examples" / "catalog.csv"
        self.returned = Path(self.temp.name) / "returned.csv"
        with self.original.open(encoding="utf-8", newline="") as source:
            self.rows = list(csv.DictReader(source))

    def write_rows(self, rows):
        with self.returned.open("w", encoding="utf-8-sig", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=list(reversed(self.rows[0])))
            writer.writeheader()
            writer.writerows(rows)

    def test_reordered_table_with_bom(self):
        self.write_rows(reversed(self.rows))
        self.assertEqual(check_returned(self.original, self.returned), "核对通过：5 卷，6 个情景。")

    def test_changed_field_that_is_still_self_consistent(self):
        self.rows[0]["pack_hi"] = "6.4"
        self.write_rows(self.rows)
        with self.assertRaisesRegex(ValueError, "pack_hi"):
            check_returned(self.original, self.returned)

    def test_missing_whole_reel(self):
        self.write_rows(self.rows[1:])
        with self.assertRaisesRegex(ValueError, "UK-7-DEMO"):
            check_returned(self.original, self.returned)

    def test_existing_destination_survives(self):
        self.returned.write_bytes(b"keep this copy")
        with self.assertRaises(FileExistsError):
            publish(self.original, self.returned)
        self.assertEqual(self.returned.read_bytes(), b"keep this copy")


if __name__ == "__main__":
    unittest.main()
