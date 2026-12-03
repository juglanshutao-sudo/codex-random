from pathlib import Path
import tempfile
import unittest

from recall import InputError, reopen, run


CASE = Path(__file__).resolve().parents[1] / "examples/u1488/case"


class ArchivedReport(unittest.TestCase):
    def test_replay_focus_and_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            report = Path(temp) / "archive"
            run(CASE, report)
            _, sample = reopen(CASE, report, sample="U1488A-14H-3-113-115")
            self.assertEqual(sample["summary"]["decision"], "lost")
            self.assertTrue(sample["pieces"])
            self.assertEqual({row["sample_id"] for row in sample["pieces"]}, {sample["summary"]["sample_id"]})
            with self.assertRaisesRegex(InputError, "unknown sample"):
                reopen(CASE, report, sample="unknown")
            with self.assertRaisesRegex(InputError, "manifest.json"):
                reopen(CASE, report, reverse=True)
            path = report / "pieces.csv"
            original = path.read_bytes()
            path.write_bytes(original.replace(b"selected", b"other", 1))
            with self.assertRaisesRegex(InputError, "pieces.csv"):
                reopen(CASE, report)
            path.unlink()
            with self.assertRaisesRegex(InputError, "missing archived"):
                reopen(CASE, report)
