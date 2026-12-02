"""Independent checks against direct deletions and the public CSV command."""
import csv
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

import consensus
from study import score_arrays

ROOT = Path(__file__).resolve().parent


class Evaluations(unittest.TestCase):
    def test_optimizer_matches_literal_deletions(self):
        rng = np.random.default_rng(620)
        for n in [2, 3, 4, 5, 10, 21, 30]:
            matrix = rng.integers(-3, 4, (125, n)).astype(float)
            optimized = score_arrays(matrix)
            for i in range(n):
                peers = np.delete(matrix, i, axis=1)
                for method, expected in [
                    ("mean_in", matrix.mean(axis=1)),
                    ("mean_out", peers.mean(axis=1)),
                    ("median_in", np.median(matrix, axis=1)),
                    ("median_out", np.median(peers, axis=1)),
                    ("external", np.zeros(125)),
                ]:
                    np.testing.assert_allclose(optimized[method][:, i], matrix[:, i]-expected, atol=2e-14)

    def cli(self, source, *arguments):
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".csv") as handle:
            handle.write(source)
            handle.flush()
            return subprocess.run([sys.executable, str(ROOT/"consensus.py"), handle.name, *arguments],
                                  capture_output=True, text=True)

    def test_two_labs_inclusive_threshold(self):
        run = self.cli("lab,value\nB,4\nA,0\n", "--scale", "1")
        self.assertEqual(run.returncode, 0, run.stderr)
        entries = list(csv.DictReader(io.StringIO(run.stdout)))
        self.assertEqual(len(entries), 8)
        self.assertTrue(all(r["flag"] == "1" for r in entries))
        self.assertEqual({r["method"] for r in entries}, set(consensus.METHODS)-{"external"})

    def test_malformed_input(self):
        for body in ["A,0\n", "A,0\nA,5\n", "A,nan\nB,2\n", "A,0,4\nB,1\n", "A,\nB,2\n"]:
            run = self.cli("lab,value\n"+body, "--scale", "1")
            self.assertEqual(run.returncode, 2, body)
            self.assertEqual(run.stdout, "")
        self.assertEqual(self.cli("lab,value\nA,0\nB,1\n", "--scale", "0").returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
