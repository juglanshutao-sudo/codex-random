import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_keyhand import CAL

ROOT = Path(__file__).resolve().parent


class WorkflowTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "reader.py"), *map(str, args)],
                              capture_output=True, text=True)

    def test_capture_correct_train_decode_and_protect_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            corpus, raw, rec, updated, model, vocab = (d / name for name in
                ["corpus.json", "edges.csv", "trace.json", "new.json", "model.json", "words"])
            corpus.write_text(json.dumps(CAL))
            raw.write_text("time_ms,state\n500,down\n625,up\n")
            vocab.write_text("E\nT\n")
            for args in [("import-edges", raw, "--id", "new", "-o", rec),
                         ("correct", corpus, rec, "T", "-o", updated),
                         ("train", updated, "-o", model)]:
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
            result = self.run_cli("decode", model, vocab, rec)
            self.assertEqual(json.loads(result.stdout)["choices"][0]["text"], "T")
            self.assertEqual(len(json.loads(updated.read_text())), 3)
            self.assertEqual(json.loads(updated.read_text())[-1]["ms"], [125])
            self.assertEqual(len(json.loads(corpus.read_text())), 2)
            self.assertNotEqual(self.run_cli("train", updated, "-o", corpus).returncode, 0)

    def test_correct_rejects_reused_id_with_changed_timings(self):
        from reader import correct
        with self.assertRaises(ValueError):
            correct(CAL, {"id": "alpha", "ms": [100]}, "T")
        repaired = correct(CAL, CAL[0], "A TE")
        self.assertEqual(len(repaired), len(CAL))
        self.assertEqual(repaired[0]["history"][-1]["previous_text"], CAL[0]["text"])

    def test_split_detects_renamed_and_numeric_reformatted_duplicate(self):
        from reader import evaluate
        with self.assertRaises(ValueError):
            evaluate(CAL, [{"id":"renamed","text":"EA T","ms":list(map(float,CAL[0]["ms"]))}], ["E","A","T","EA"])

    def test_holdout_does_not_train_on_test_text_or_read_test_dictionary(self):
        from reader import evaluate
        report = evaluate(CAL, [{"id":"other","text":"T","ms":[128]}], ["E"])
        self.assertEqual(report["trained"]["exact"], 0)
        self.assertEqual(report["rows"][0]["trained"], "E")
        self.assertEqual(report["rows"][0]["in_vocabulary"], False)


class ReviewRegressions(unittest.TestCase):
    def test_correction_preserves_record_provenance_and_measurements(self):
        from reader import correct
        provenance = {"station": " Dock A ", "operator": "LQ", "recorded_utc": "2026-05-01T12:30Z"}
        tagged = dict(CAL[0], source=provenance)
        repaired = correct([tagged, CAL[1]], CAL[0], "A TE")
        self.assertEqual(repaired[0]["source"], provenance)
        self.assertEqual(repaired[0]["ms"], CAL[0]["ms"])
        new = correct([], tagged, tagged["text"])
        self.assertEqual(new[0]["source"], provenance)

    def test_training_rejects_subnanosecond_input_at_ingestion(self):
        import keyhand as kh
        for factor in [1e-70, 1e-20]:
            scaled = [dict(row, ms=[x*factor for x in row["ms"]]) for row in CAL]
            with self.subTest(factor=factor), self.assertRaises(ValueError):
                kh.fit(scaled)
