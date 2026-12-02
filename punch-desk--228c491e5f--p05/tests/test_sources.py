import subprocess
import sys
import unittest
from pathlib import Path


class CardProvenance(unittest.TestCase):
    def test_matched_punches_keep_source_line(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run([sys.executable, "punch_desk.py", "card", "examples/club-night",
                                 "--bib", "001"], cwd=root, capture_output=True, text=True, check=True)
        controls = [line for line in result.stdout.splitlines() if line.rstrip().endswith(" OK")]
        self.assertEqual([line.split()[-2] for line in controls if "punches.csv:" in line],
                         ["punches.csv:2", "punches.csv:5", "punches.csv:6"])
