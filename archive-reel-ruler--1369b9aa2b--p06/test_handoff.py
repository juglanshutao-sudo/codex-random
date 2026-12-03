import csv
import io
from pathlib import Path
import unittest

from ruler import verify, catalog, FIELDS, RESULTS

EXAMPLES = Path(__file__).resolve().parent / "examples"


def read_csv_file(name):
    return (EXAMPLES / name).read_bytes().decode("utf-8")


def as_sheet(rows):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=FIELDS+RESULTS)
    writer.writeheader()
    writer.writerows(rows)
    out.seek(0)
    return out


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.rows = list(csv.DictReader(io.StringIO(read_csv_file("catalog.csv"), newline="")))

    def test_order_independent_and_round_trip(self):
        expected = "核对通过：5 卷，6 个情景。"
        self.assertEqual(verify(as_sheet(reversed(self.rows))), expected)
        self.assertEqual(verify(as_sheet(self.rows), io.StringIO(read_csv_file("bench.csv"))), expected)

    def test_altered_length(self):
        self.rows[0]["ft_lo"] = "376.0"
        with self.assertRaisesRegex(ValueError, "ft_lo"):
            verify(as_sheet(self.rows))

    def test_missing_one_speed(self):
        with self.assertRaisesRegex(ValueError, "缺少.*BOX-12"):
            verify(as_sheet(self.rows[:2] + self.rows[3:]))

    def test_lost_reel_or_changed_basis_with_source(self):
        for rows in [self.rows[1:], [dict(r, basis="改录") for r in self.rows]]:
            with self.assertRaises(ValueError):
                verify(as_sheet(rows), io.StringIO(read_csv_file("bench.csv")))

    def test_duplicate_and_conflicting_sources(self):
        with self.assertRaisesRegex(ValueError, "重复"):
            verify(as_sheet(self.rows + self.rows[:1]))
        self.rows[3]["basis"] += "?"
        with self.assertRaisesRegex(ValueError, "basis"):
            verify(as_sheet(self.rows))

    def test_legacy_card_return(self):
        data = io.StringIO(newline="")
        w = csv.DictWriter(data, fieldnames=FIELDS)
        w.writeheader()
        entry = {k:self.rows[0][k] for k in FIELDS}
        entry["basis"] = "first\rsecond"
        w.writerow(entry)
        data.seek(0)
        actual = list(csv.DictReader(io.StringIO(catalog(data), newline="")))
        self.assertEqual(actual[0]["basis"], entry["basis"])
        self.assertEqual(len(actual), 1)
