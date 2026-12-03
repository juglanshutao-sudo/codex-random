import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from burst import write_scan
from report import fractions, read_run, summarize


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        write_scan((10, 11, 12, 13, 14, 15), (2, 3), self.path)

    def change_csv(self, name, edit):
        path = self.path / name
        with path.open() as source:
            reader = csv.DictReader(source)
            fields = reader.fieldnames
            rows = list(reader)
        edit(rows)
        with path.open("w", newline="") as dest:
            writer = csv.DictWriter(dest, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def test_adjacent_depths_and_conditional_denominator(self):
        with redirect_stdout(io.StringIO()) as out:
            summarize(*read_run(self.path))
        self.assertIn("2 -> 3 at width 9", out.getvalue())
        self.assertIn("bad=12/40 bad_given_delivered=12/12", out.getvalue())
        self.assertIn("bad=32/40 bad_given_delivered=32/32", out.getvalue())
        rows = read_run(self.path)[1]
        no_deliveries = next(row for row in rows if row["starts"] == row["rejected"])
        self.assertIn("bad_given_delivered=n/a (no deliveries)", fractions(no_deliveries))

    def test_archive_rejects_damaged_inputs(self):
        cases = [
            ("counts.csv", lambda r: r[0].update(accepted_bad="1"), "accepted_bad"),
            ("counts.csv", lambda r: r[0].update(word_clean="0"), "word totals"),
            ("counts.csv", lambda r: r[0].update(recovered="0"), "recovered"),
            ("counts.csv", lambda r: r[0].update(starts="9"), "start count"),
            ("counts.csv", lambda r: r.pop(0), "missing"),
            ("starts.csv", lambda r: r.append(r[0]), "duplicate"),
            ("starts.csv", lambda r: r[0].update(outcomes_in_start_order="!"*48), "symbol"),
        ]
        for filename, edit, error in cases:
            with self.subTest(filename=filename, error=error):
                file = self.path / filename
                clean = file.read_bytes()
                self.change_csv(filename, edit)
                with self.assertRaisesRegex(ValueError, error):
                    read_run(self.path)
                file.write_bytes(clean)
        file = self.path / "run.json"
        meta = json.loads(file.read_text())
        meta["trials"] -= 1
        file.write_text(json.dumps(meta))
        with self.assertRaisesRegex(ValueError, "trials"):
            read_run(self.path)


if __name__ == "__main__":
    unittest.main()
