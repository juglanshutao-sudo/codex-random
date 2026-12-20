"""Field-level receipt and destination guarantees; Calc itself is tested by the host replay."""
import csv
import os
from pathlib import Path
from subprocess import CompletedProcess
import tempfile
import unittest
from unittest.mock import patch

from calc_handoff import check_returned, convert, publish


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

    def test_partial_or_empty_product_is_terminal(self):
        for rc, contents in ((1, b"partial table"), (0, b"")):
            with self.subTest(rc=rc):
                def native(command, **kwargs):
                    outdir = Path(command[command.index("--outdir") + 1])
                    (outdir / "catalog.csv").write_bytes(contents)
                    return CompletedProcess(command, rc, "", "")

                stage = Path(self.temp.name) / str(rc)
                with self.original.open("rb") as fd, patch("calc_handoff.subprocess.run", side_effect=native) as run:
                    with self.assertRaises(ValueError):
                        convert(self.original, stage, "csv", queue_fd=fd.fileno())
                    self.assertEqual(run.call_count, 1)

    @unittest.skipUnless(os.name == "posix" and os.geteuid() != 0, "requires POSIX directory permissions")
    def test_inaccessible_product_is_not_treated_as_missing(self):
        locked = []

        def native(command, **kwargs):
            outdir = Path(command[command.index("--outdir") + 1])
            (outdir / "catalog.csv").write_bytes(b"partial")
            outdir.chmod(0)
            locked.append(outdir)
            return CompletedProcess(command, 1, "", "")

        try:
            with self.original.open("rb") as fd, patch("calc_handoff.subprocess.run", side_effect=native) as run:
                with self.assertRaises(PermissionError):
                    convert(self.original, Path(self.temp.name) / "stage", "csv", queue_fd=fd.fileno())
                self.assertEqual(run.call_count, 1)
        finally:
            for directory in locked:
                directory.chmod(0o700)


if __name__ == "__main__":
    unittest.main()
