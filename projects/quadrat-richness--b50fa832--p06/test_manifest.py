import csv
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from analyze import analyze


class ManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(__file__).parent / "evidence/surveys.csv.gz"
        with gzip.open(source, "rt", newline="") as f:
            cls.rows = [r for r in csv.DictReader(f) if r["map_id"]=="0" and r["rep"]=="0"]

    def check_corrupt(self, rows):
        with TemporaryDirectory() as tmp:
            source = Path(tmp)/"damaged.gz"
            with gzip.open(source, "wt", newline="") as f:
                writer=csv.DictWriter(f, fieldnames=self.rows[0])
                writer.writeheader()
                writer.writerows(rows)
            destination=Path(tmp)/"inference"
            with self.assertRaises(ValueError):
                analyze(source, destination, maps=1, reps=1)
            self.assertFalse(destination.exists())

    def test_paired_rows_missing_from_one_map(self):
        keep=[r for r in self.rows if not (
            r["pattern"]=="patch3" and r["boundary"]=="torus" and r["margin"]=="heavy"
            and r["plots"]=="16" and r["design"] in {"nearest","stratified"})]
        self.check_corrupt(keep)

    def test_duplicate_uniform_and_mixed_seed(self):
        uniform=next(r for r in self.rows if r["design"]=="uniform")
        self.check_corrupt(self.rows+[uniform])
        self.check_corrupt([dict(self.rows[0],base_seed="99"),*self.rows[1:]])
