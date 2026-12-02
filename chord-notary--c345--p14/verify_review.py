"""Regression and field-workflow checks at the command-line interface."""
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class ReviewCLI(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.dir = Path(self.work.name)
        self.model = ROOT / "evidence/model.json"
        self.score = ROOT / "data/sevenths.json"
        self.doc = self.dir / "timeline.json"
        self.sheet = self.dir / "review.tsv"

    def cli(self, *args, expected=0):
        result = subprocess.run([sys.executable, "-B", ROOT / "notary.py", *args],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stderr or result.stdout)
        return result

    def annotate(self):
        self.cli("annotate", self.model, self.score, self.doc)

    def queue(self, *options):
        self.cli("review-pack", self.model, self.doc, self.sheet, *options)
        with self.sheet.open(newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f, delimiter="\t"))

    def write_sheet(self, rows):
        with self.sheet.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys(), delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    def test_invalid_label_is_rejected_during_training(self):
        bad = self.dir / "training.tsv"
        model = self.dir / "new.json"
        bad.write_text("piece\tchord_sequence\nturn\tN@- C:\u200bmaj@60,64,67\n")
        err = self.cli("train", bad, model, expected=1).stderr
        self.assertIn("turn", err)
        self.assertIn("2", err)
        self.assertFalse(model.exists())
        model.write_bytes(self.model.read_bytes())
        self.cli("train", bad, model, expected=1)
        self.assertEqual(model.read_bytes(), self.model.read_bytes())

    def test_visible_unicode_roundtrips_and_invalid_saved_model_fails(self):
        source = self.dir / "training.tsv"
        model = self.dir / "params"
        source.write_text("piece\tchord_sequence\n桥\tG♭:maj@54,58,61 N@- C♯:min@61,64,68\n")
        self.cli("train", source, model)
        self.cli("annotate", model, ROOT / "data/draft.json", self.doc)
        self.assertEqual(set(json.loads(model.read_text())["labels"]), {"G♭:maj", "C♯:min"})
        invalid = json.loads(model.read_text())
        invalid["labels"][0] = "C:\u200bmin"
        model.write_text(json.dumps(invalid))
        absent = self.dir / "absent"
        self.cli("annotate", model, ROOT / "data/draft.json", absent, expected=1)
        self.assertFalse(absent.exists())

    def test_full_length_seventh_witness_and_ornament_controls(self):
        self.annotate()
        original = json.loads(self.doc.read_text())
        seventh = original["rows"][1]
        self.assertEqual(seventh["flags"], [])
        self.assertEqual(seventh["model_label"], "C:maj")
        self.assertAlmostEqual(seventh["posterior"]["C:maj"], 0.90725466)
        self.assertEqual(seventh["unsupported_share"], 0.2)
        rows = self.queue()
        self.assertEqual([r["segment"] for r in rows], ["2", "7"])
        self.assertIn("maj7-b:71", rows[0]["witnesses"])
        self.assertIn("sus-f:65", rows[1]["witnesses"])
        self.assertIn("持续低频音", rows[0]["reasons"])
        self.assertEqual(rows[0]["score_sha256"], hashlib.sha256(self.score.read_bytes()).hexdigest())
        self.sheet.unlink()
        rows = self.queue("--all")
        self.assertEqual(len(rows), len(original["rows"]))
        self.assertFalse(rows[8]["witnesses"])  # Short neighbour.
        self.assertEqual(rows[11]["model_label"], "C:maj")
        self.assertEqual(rows[11]["reasons"], "")  # Four short B attacks: documented missed seventh.

    def test_batch_actions_are_atomic_traceable_and_resumable(self):
        self.annotate()
        rows = self.queue()
        rows[0].update(decision="C:maj7", reason="长 B，七和弦")
        rows[1].update(decision="C:maj", reason="")  # One incomplete decision.
        self.write_sheet(rows)
        before = self.doc.read_bytes()
        self.cli("apply-review", self.doc, self.sheet, expected=1)
        self.assertEqual(self.doc.read_bytes(), before)
        rows[1]["reason"] = "F 是延留音，保留 C:maj"
        self.write_sheet(rows[::-1])  # Sorting in a spreadsheet preserves segment IDs.
        self.cli("apply-review", self.doc, self.sheet)
        after = self.doc.read_bytes()
        reopened = self.cli("show", self.doc, "--segment", "2").stdout
        self.assertIn("C:maj7", reopened)
        self.assertIn("长 B，七和弦", reopened)
        self.assertEqual(json.loads(after)["rows"][6]["edits"][0]["to"], "C:maj")
        self.cli("apply-review", self.doc, self.sheet, expected=1)
        self.assertEqual(self.doc.read_bytes(), after)
        self.sheet.unlink()
        self.assertEqual(self.queue(), [])

    def test_published_review_sheet_recreates_archived_audit(self):
        self.annotate()
        self.cli("apply-review", self.doc, ROOT / "evidence/sevenths-decisions.tsv")
        self.queue("--all")
        self.assertEqual(self.sheet.read_bytes(), (ROOT / "evidence/sevenths-audit.tsv").read_bytes())

    def test_frozen_v1_timeline_can_open_a_review_sheet(self):
        self.doc.write_bytes((ROOT / "evidence/review.json").read_bytes())
        rows = self.queue()
        self.assertEqual([r["segment"] for r in rows], ["2"])
        self.sheet.unlink()
        rows = self.queue("--all")
        self.assertEqual(rows[5]["expected"], "B:dim")
        self.assertEqual(rows[5]["revision"], "1")

    def test_racing_batch_and_individual_edit_preserve_exactly_one_winner(self):
        self.annotate()
        rows = self.queue()
        rows[0].update(decision="C:maj7", reason="批量复核")
        self.write_sheet(rows)
        commands = [("apply-review", self.doc, self.sheet),
                    ("correct", self.doc, "2", "C:other", "--expect", "C:maj", "--reason", "独立复核")]
        children = [subprocess.Popen([sys.executable, "-B", ROOT / "notary.py", *command],
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE) for command in commands]
        for child in children:
            child.communicate(timeout=15)
        self.assertEqual(sorted(child.returncode for child in children), [0, 1])
        row = json.loads(self.doc.read_text())["rows"][1]
        self.assertEqual(len(row["edits"]), 1)
        self.assertIn(row["final"], ["C:maj7", "C:other"])

    def test_boundaries_for_stale_duplicate_and_foreign_inputs(self):
        self.annotate()
        rows = self.queue()
        rows[0].update(decision="C:maj7", reason="听辨")
        self.write_sheet([rows[0], rows[0]])
        before = self.doc.read_bytes()
        self.cli("apply-review", self.doc, self.sheet, expected=1)
        self.assertEqual(self.doc.read_bytes(), before)
        self.write_sheet(rows)
        other_score = self.dir / "other-score"
        data = json.loads(self.score.read_text())
        data["title"] = "其他版本"
        other_score.write_text(json.dumps(data))
        other_doc = self.dir / "other-doc"
        self.cli("annotate", self.model, other_score, other_doc)
        unrelated = other_doc.read_bytes()
        self.cli("apply-review", other_doc, self.sheet, expected=1)
        self.assertEqual(unrelated, other_doc.read_bytes())
        self.cli("correct", self.doc, "2", "C:maj", "--expect", "C:maj", "--reason", "已核")
        updated = self.doc.read_bytes()
        self.cli("apply-review", self.doc, self.sheet, expected=1)
        self.assertEqual(updated, self.doc.read_bytes())
        altered = self.dir / "model"
        altered.write_bytes(self.model.read_bytes() + b"\n")
        target = self.dir / "queue2"
        self.cli("review-pack", altered, self.doc, target, expected=1)
        self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
