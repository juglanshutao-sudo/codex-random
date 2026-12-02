"""Exercise opaque sheet stacking, from exported PDF to expected master outline."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parent


class AssemblyTest(unittest.TestCase):
    def run_proof(self,*args):
        return subprocess.run([sys.executable,"-B",str(ROOT/"assemble.py"),str(ROOT/"demo/360mm-letter"),*args],
                              text=True,capture_output=True)

    def test_two_axis_control_and_omissions(self):
        control=self.run_proof()
        self.assertEqual(control.returncode,0,control.stderr)
        self.assertEqual(json.loads(control.stdout)["absent"],0)
        for edge in ("left","top"):
            with self.subTest(edge=edge):
                damaged=self.run_proof("--leave-edge","R2C2",edge,"--leave-edge","R3C2",edge)
                self.assertEqual(damaged.returncode,1,damaged.stderr)
                self.assertGreater(json.loads(damaged.stdout)["absent"],10)

    def test_locates_shift_and_rejects_unknown_sheet(self):
        shifted=self.run_proof("--shift","R2C2","3","0")
        self.assertEqual(shifted.returncode,1,shifted.stderr)
        counts=json.loads(shifted.stdout)["gap_samples_by_covering_sheet"]
        self.assertIn("R2C2",counts)
        self.assertGreater(counts["R2C2"],100)
        self.assertEqual(self.run_proof("--shift","R9C9","3","0").returncode,2)
        self.assertEqual(self.run_proof("--leave-edge","R1C1","left").returncode,2)
