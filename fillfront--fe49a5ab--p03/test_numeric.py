import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

class NumericEvidence(unittest.TestCase):
    def run_matrix(self, matrix):
        with tempfile.TemporaryDirectory() as scratch:
            source = Path(scratch)/"matrix.json"
            source.write_text(json.dumps(matrix))
            return subprocess.run([sys.executable,"-B","fillfront.py","numeric",str(source)],
                                  capture_output=True,text=True)

    def test_cancellation_is_recorded_at_original_vertices(self):
        run=self.run_matrix([[1,1,1],[1,2,1],[1,1,2]])
        self.assertEqual(run.returncode,0,run.stderr)
        result=json.loads(run.stdout)
        self.assertEqual(result["symbolic_nnz"],6)
        self.assertEqual(result["exact_nnz"],5)
        self.assertEqual(result["vanished"],[[1,2]])

    def test_numeric_study_replays_saved_cases(self):
        run = subprocess.run([sys.executable, "-B", "fillfront.py", "numeric-study"],
                             capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(len(run.stdout.splitlines()), 37)
        self.assertEqual(run.stdout, Path("evidence/numeric-family.csv").read_bytes())

    def test_indefinite_matrix_halts_at_pivot(self):
        run=self.run_matrix([[1,2],[2,1]])
        self.assertEqual(run.returncode,2)
        self.assertIn("positive",run.stderr)
