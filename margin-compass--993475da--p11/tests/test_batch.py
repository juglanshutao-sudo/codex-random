from pathlib import Path
import tempfile
import unittest

from PIL import Image

from margin_compass.batch import prepare, read, release
from margin_compass.batch_probe import replace_choices
from margin_compass.estimate import digest

SOURCE = Path(__file__).resolve().parents[1] / "example/press-sheet.jpg"


class QueueTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.queue = self.root / "q"
        self.out = self.root / "out"
        self.csv = self.queue / "decisions.csv"
        self.source = self.root / "sheet.jpg"
        self.source.write_bytes(SOURCE.read_bytes())
        self.blank = self.root / "blank.png"
        Image.new("L", (110, 120), 255).save(self.blank)
        prepare([self.source, self.blank], self.queue)

    def test_partial_release_then_retry(self):
        replace_choices(self.csv, {"p0001": {"action": "accept", "reviewer": "dd"},
                                   "p0002": {"action": "accept", "reviewer": "dd"}})
        result = release(self.queue, self.out)
        self.assertEqual([r["result"] for r in result["pages"]], ["exported", "error"])
        old_hash = digest(self.out / "p0001/provenance.json")
        replace_choices(self.csv, {"p0002": {"action": "override", "source_angle": "0",
                                              "note": "Known blank."}})
        result = release(self.queue, self.out)
        self.assertEqual([r["result"] for r in result["pages"]], ["already_final", "exported"])
        self.assertEqual(digest(self.out / "p0001/provenance.json"), old_hash)
        (self.out / "p0001/corrected.png").write_bytes(b"damaged")
        self.assertEqual(release(self.queue, self.out)["errors"], 1)

    def test_changed_input_pending_and_skip(self):
        replace_choices(self.csv, {"p0001": {"action": "accept", "reviewer": "dd"}})
        self.source.write_bytes(self.blank.read_bytes())
        report = release(self.queue, self.out)
        self.assertEqual([r["result"] for r in report["pages"]], ["error", "pending"])
        self.assertFalse((self.out / "p0001").exists())
        self.source.write_bytes(SOURCE.read_bytes())
        change = {"action": "skip", "reviewer": "dd", "note": "Separator."}
        replace_choices(self.csv, {"p0002": change})
        self.assertEqual(release(self.queue, self.out)["errors"], 0)
        skip = self.out / "p0002/skip.json"
        self.assertEqual(read(skip)["decision"]["action"], "skip")
        self.assertFalse((skip.parent / "corrected.png").exists())
        replace_choices(self.csv, {"p0002": {"note": "Revised explanation."}})
        self.assertEqual(release(self.queue, self.out)["errors"], 1)
        self.assertEqual(read(skip)["decision"]["note"], "Separator.")

    def test_tampered_review_or_duplicate_csv_is_rejected(self):
        replace_choices(self.csv, {"p0001": {"action": "accept", "reviewer": "dd"}})
        (self.queue / "reviews/p0001/preview.png").write_bytes(b"other")
        self.assertEqual(release(self.queue, self.out)["errors"], 1)
        rows = self.csv.read_text().splitlines()
        self.csv.write_text("\n".join(rows + [rows[1]]) + "\n")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            release(self.queue, self.out)

    def test_unreadable_input_does_not_drop_siblings(self):
        q = self.root / "another"
        report = prepare([self.blank, self.root / "missing.png"], q)
        self.assertEqual(report["reviewable"], 1)
        self.assertEqual(report["total"], 2)
        release(self.queue, self.out)
        with self.assertRaisesRegex(ValueError, "another queue"):
            release(q, self.out)
        result = release(q, self.root / "other_out")
        self.assertEqual([r["result"] for r in result["pages"]], ["pending", "error"])
