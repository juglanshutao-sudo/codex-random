import unittest
from pathlib import Path
from folder_vote import evaluate, stress, read


class FoldDiagnostics(unittest.TestCase):
    def test_training_class_only_in_held_group(self):
        data = [{"path":"design/cover.jpg","label":"design","group":"a"},
                {"path":"b/archive.pdf","label":"archive","group":"b"},
                {"path":"c/records.pdf","label":"archive","group":"c"}]
        report = evaluate(data)
        self.assertEqual(report["untrainable_rows"], 1)
        self.assertEqual([r["trainable"] for r in report["folds"]], [False, True, True])
        self.assertEqual(report["folds"][0]["unseen_labels"], ["design"])
        self.assertIsNone(report["rows"][0]["suggestion"])
        self.assertEqual(report["rows"][0]["reason"], "untrainable fold")
        single = evaluate(data[:1])
        self.assertEqual(single["untrainable_rows"], 1)
        self.assertIsNone(single["rows"][0]["majority"])

    def test_stress_reuses_default_and_counts_on_same_rows(self):
        data = read(Path(__file__).parent / "examples/labelled.json")
        normal = evaluate(data)
        selected = [r for r in normal["rows"] if r["suggestion"] is not None]
        report = stress(data)["cells"]
        self.assertEqual(report[1]["accepted"], len(selected))
        self.assertEqual(report[1]["correct_accepted"], normal["correct_accepted"])
        self.assertEqual(report[1]["majority_correct_on_accepted"],
                         sum(r["majority"] == r["label"] for r in selected))
        self.assertEqual(report[4]["accepted"], 0)
        self.assertGreater(report[7]["accepted"], report[7]["correct_accepted"])
        for lo, hi in ((0, 2), (3, 5), (6, 8)):
            self.assertGreaterEqual(report[lo]["accepted"], report[hi]["accepted"])
