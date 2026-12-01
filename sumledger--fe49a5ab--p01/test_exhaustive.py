import csv
import io
import subprocess
import sys
import unittest

class ExhaustiveControl(unittest.TestCase):
    def test_nested_control_enumerates_every_order_once(self):
        proc = subprocess.run([sys.executable,"-B","sumledger.py","nested-orders"],
                              text=True,capture_output=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        rows=list(csv.DictReader(io.StringIO(proc.stdout)))
        self.assertEqual(len({r["operand_indices"] for r in rows}),120)
        self.assertEqual(len(rows),120)
        self.assertTrue(all(float.fromhex(r["fsum"]) == 1 for r in rows))
        self.assertEqual(sum(float.fromhex(r["neumaier"]) == 1 for r in rows),56)
