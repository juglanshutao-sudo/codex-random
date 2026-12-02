from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import json


ROOT = Path(__file__).resolve().parents[1]


class FitEntryPoint(unittest.TestCase):
    def invoke(self, source, work, *options):
        return subprocess.run([sys.executable, "-B", str(ROOT/"fit.py"), str(source),
                               "--out", str(work/"fit"), *options], capture_output=True, text=True)

    def test_short_row_reports_field_and_line(self):
        with TemporaryDirectory() as temp:
            work = Path(temp)
            source = work/"short.csv"
            source.write_text("period_h,flux_w_m2\n24\n")
            proc = self.invoke(source, work)
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertIn("line 2", proc.stderr)
            self.assertIn("flux_w_m2", proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)
            self.assertFalse((work/"fit").exists())

    def test_single_cell_is_a_resolution_warning(self):
        with TemporaryDirectory() as temp:
            work = Path(temp)
            proc = self.invoke(ROOT/"examples/plaster-wide.csv",work,"--size","11")
            self.assertEqual(proc.returncode,0,proc.stderr)
            result = json.loads(proc.stdout)
            self.assertEqual(result["cells"], 1)
            self.assertEqual(result["span_resolution"], "single_cell")
            self.assertIn("refine", proc.stderr)


if __name__ == "__main__":
    unittest.main()
