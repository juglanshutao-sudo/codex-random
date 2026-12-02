import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
BIN = [sys.executable, "-B", str(ROOT / "finger.py")]


class CLITests(unittest.TestCase):
    def cmd(self, *args):
        self.assertTrue((ROOT / "finger.py").is_file(), "command line interface is required")
        return subprocess.run([*BIN, *map(str, args)], capture_output=True, text=True)

    def test_retrain_predict_pin_and_provenance(self):
        with tempfile.TemporaryDirectory() as d:
            target = pathlib.Path(d) / "model.json"
            result = self.cmd("train", "--output", target)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(target.read_text())["training_pieces"], 32)
            result = self.cmd("suggest", "--model", target, "--notes", "C4 D4 E4 F4", "--pin", "2=5", "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            out = json.loads(result.stdout)
            self.assertEqual(out["fingers"][1], 5)
            self.assertEqual(out["marginals"][1], [0,0,0,0,1])
            self.assertEqual(len(out["model_sha256"]), 64)

    def test_bad_pin_empty_input_and_broken_checkpoint(self):
        for options in (["--notes", "C4", "--pin", "2=2"], ["--notes", "C4", "--pin", "1=2", "--pin", "1=3"],
                        ["--notes", ""], ["--notes", "C4", "--model", __file__]):
            proc = self.cmd("suggest", *options)
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn("Traceback", proc.stderr)

    def test_evaluation_records_raw_counts_and_leakage(self):
        result = self.cmd("evaluate")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["pieces"], len(report["raw"]))
        self.assertEqual(report["free_positions"], report["notes"] - report["pieces"])
        self.assertEqual(report["pins_satisfied"], report["pieces"])
        self.assertEqual(report["correct"]["viterbi"], sum(r["correct"]["viterbi"] for r in report["raw"]))
        proc = self.cmd("evaluate", "--test", ROOT / "data/train.tsv")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("泄漏", proc.stderr)
