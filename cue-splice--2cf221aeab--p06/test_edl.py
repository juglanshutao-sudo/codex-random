import csv
import io
import tempfile
import unittest
from pathlib import Path

from cue_splice import reconform


class CutImport(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.edl = Path(self.temp.name) / "picture.edl"
        self.sample = Path("examples/rehearsal.edl").read_text()

    def run_sheet(self, content, reel="OLD"):
        self.edl.write_text(content)
        return reconform("29.97df", Path("examples/cues.csv"), self.edl, reel, True)

    def test_expanded_coverage(self):
        bundle = self.run_sheet(self.sample)
        rows = list(csv.reader(io.StringIO(bundle["coverage.csv"].decode())))
        self.assertEqual(rows[1:], [["1798", "1800", "1", "2"], ["1800", "1802", "2", "4"]])
        blank = self.run_sheet(self.sample.replace("00:01:00:02 00:01:00:04", "00:01:00:05 00:01:00:07"))
        self.assertIn(b"1802,1803,0,0", blank["coverage.csv"])

    def test_bad_edits(self):
        for content in (self.sample.replace("DROP FRAME", "NON-DROP FRAME"),
                        self.sample.replace("INSERT V C", "INSERT V D"),
                        self.sample.replace("00:10:01:06", "00:10:01:07"),
                        self.sample.replace("002 INSERT", "001 INSERT"),
                        self.sample.replace("00:10:00:04 00:10:01:04", "00:10:00:03 00:10:01:03"),
                        self.sample + "M2 OLD 010.0 00:00:00:00\n"):
            with self.subTest(content=content), self.assertRaises(ValueError):
                self.run_sheet(content)
        with self.assertRaisesRegex(ValueError, "no video cut"):
            self.run_sheet(self.sample, "ABSENT")


if __name__ == "__main__":
    unittest.main()
