from pathlib import Path
import csv
import json
import subprocess
import sys
import tempfile
import unittest

import numpy as np

LAB = Path(__file__).with_name("lab.py")


def run(*args):
    return subprocess.run([sys.executable, "-B", str(LAB), *map(str, args)],
                          text=True, capture_output=True)


class WorkflowTest(unittest.TestCase):
    def test_export_replay_and_reject_edits(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "run"
            args = ["run", "--n", "24", "--k", "4", "--cal", "100", "--trials", "60", "--out", out]
            made = run(*args)
            self.assertEqual(made.returncode, 0, made.stderr)
            with (out / "summary.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 6)
            first = rows[0]
            self.assertEqual((first["law"], first["method"]), ("uniform", "continuous"))
            self.assertEqual(int(first["reject"]), 60)
            case = out / "case-n24-k4.json"
            replayed = run("replay", case)
            self.assertEqual(replayed.returncode, 0, replayed.stderr)
            example = json.loads(replayed.stdout)
            self.assertLessEqual(example["p"]["continuous"], .05)
            self.assertGreater(example["p"]["matched_conservative"], .05)
            self.assertEqual(sum(example["gaps"]), 4)
            self.assertNotEqual(run(*args).returncode, 0)
            data = json.loads(case.read_text())
            data["ticks"][0] = 4
            case.write_text(json.dumps(data))
            self.assertNotEqual(run("replay", case).returncode, 0)

    def test_selected_law_and_reproducible_raw(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a", Path(d) / "b"
            args = ["run", "--n", "5", "--k", "6", "--law", "bimodal",
                    "--cal", "31", "--trials", "19", "--seed", "7", "--out"]
            for path in (a,b):
                proc = run(*args, path)
                self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual((a/"summary.csv").read_bytes(), (b/"summary.csv").read_bytes())
            with np.load(a/"n5-k6.npz") as raw, np.load(b/"n5-k6.npz") as other:
                self.assertNotIn("uniform", raw)
                for key in raw:
                    np.testing.assert_array_equal(raw[key], other[key])

    def test_invalid_grid(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "run"
            result = run("run", "--n", "0", "--out", out)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
