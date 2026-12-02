from fractions import Fraction
from pathlib import Path
import unittest

from stripecheck import inspect, scan
from test_pitch import narrow_row

SAMPLES = Path(__file__).resolve().parents[1]/"samples"


class Interior(unittest.TestCase):
    def test_submodule_islands_in_independent_pdf(self):
        r=inspect(SAMPLES/"offcenter.png",[150,174,200])
        self.assertEqual(r["status"],"review")
        self.assertEqual(r["decoded_counts"],{"4006381333931":3})
        clean, dirty, last = r["rows"]
        self.assertEqual(clean["interior"]["anomalies"],[])
        self.assertEqual(last["interior"]["anomalies"],[])
        self.assertEqual(dirty["different_modules"],[])
        self.assertEqual(dirty["issues"],["interior_defect"])
        actual=[(m["kind"],m["span"],m["module_range"]) for m in dirty["interior"]["anomalies"]]
        self.assertEqual(actual,[("missing_ink",[344,346],[21,22]),("extra_ink",[425,426],[32,33])])
        self.assertEqual(len(dirty["interior"]["tested_by_module"]),95)
        self.assertEqual(dirty["interior"]["mismatch_px"],3)

    def test_low_density_reports_scope(self):
        row=inspect(SAMPLES/"proof.png",[42])["rows"][0]
        self.assertEqual(row["interior"]["status"],"undersampled")
        self.assertNotIn("interior_defect",row["issues"])

    def test_clean_noninteger_phase_and_edge_jitter(self):
        for pitch in (Fraction("4.2"),Fraction("7.7")):
            for phase in (0,4,9,17):
                row=narrow_row("commons.png",lambda i:21+2*i,pitch,phase)
                result=scan(bytes([255])*100+row+bytes([255])*100,0)
                self.assertEqual(result["issues"],[])
                self.assertGreater(result["interior"]["tested_px"],0)
