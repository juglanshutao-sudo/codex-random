import json
from pathlib import Path
import subprocess
import sys
import unittest


class CountTest(unittest.TestCase):
    def count(self, fixture):
        proc = subprocess.run([sys.executable,"-B","orchard.py","count",fixture],
                              text=True,capture_output=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        return json.loads(proc.stdout)

    def test_partial_frontier_counts_mixed_levels(self):
        # 1 parent mod 4 and 2 parents mod 8 cover at most 4+4 mod 16.
        row = self.count("evidence/singular.partial.json")
        self.assertEqual((row["lower"],row["upper"],row["exact"]), (0,8,False))
        self.assertEqual(row["pending_by_level"], {"2":1,"3":2})

    def test_complete_count_and_untrusted_certificate(self):
        row = self.count("evidence/singular.complete.json")
        self.assertEqual((row["lower"],row["upper"],row["exact"]), (4,4,True))
        proc = subprocess.run([sys.executable,"-B","orchard.py","count","examples/tampered.json"],
                              text=True,capture_output=True)
        self.assertEqual(proc.returncode,2)
        self.assertEqual(proc.stdout,"")
