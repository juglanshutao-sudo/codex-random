import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent

class LabSession(unittest.TestCase):
    def test_walking_back_and_to_boundary(self):
        p = subprocess.run([sys.executable, "-B", "tag.py", "walk", "examples/phase-trap.json"],
                           cwd=ROOT, input="next\nnext\nback\ngo 0\ngo 3\nquit\n",
                           text=True, capture_output=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("queue=ε", p.stdout)
        self.assertEqual(p.stdout.count("t=1  pc=1  queue=1"), 2)
        self.assertIn("outside 0..2", p.stdout)

    def test_window(self):
        p = subprocess.run([sys.executable, "-B", "tag.py", "trace",
                            "examples/woods-neary.json", "--start", "2", "--count", "2",
                            "--steps", "4"], cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("t=2  pc=2  queue=1010", p.stdout)
        self.assertIn("t=3  pc=0  queue=01011", p.stdout)
        self.assertNotIn("t=4  pc=", p.stdout)
