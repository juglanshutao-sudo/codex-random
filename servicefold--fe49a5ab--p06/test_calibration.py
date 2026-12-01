import shutil
from pathlib import Path
import tempfile
import unittest

from calibration import Calibration
from gtfs import Feed
from servicefold import audit

ROOT = Path(__file__).parent


def scale(values, metres):
    return Calibration([dict(shape_dist_traveled=v,shape_pt_sequence=i)
                        for i,v in enumerate(values)], metres)


class CalibrationTests(unittest.TestCase):
    def test_sparse_arbitrary_units(self):
        s = scale(["40","","80","100"],[0,100,500,1200])
        self.assertEqual(s.interpolate(60),(250,None))
        self.assertEqual(s.interpolate(90),(850,None))
        self.assertEqual(s.interpolate(80),(500,None))
        self.assertEqual(s.interpolate(5),(None,"declared-out-of-range"))

    def test_ambiguous_and_missing_scale(self):
        for values in [["1","1","2"],["8","4","2"],["","","2"]]:
            self.assertEqual(scale(values,[0,40,100]).interpolate(1),(None,"declared-uncalibrated"))
        self.assertEqual(scale(["2","2","3"],[0,0,100]).interpolate(2.5),(50,None))

    def test_invalid_number(self):
        for invalid in ["nan","inf","-3","a"]:
            with self.assertRaisesRegex(ValueError, "invalid shape_dist_traveled"):
                scale(["0",invalid],[0,2])

    def test_declared_vs_fit_with_reversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/"reversed"
            shutil.copytree(ROOT/"examples/reversed",folder)
            (folder/"shapes.txt").write_text("shape_id,shape_pt_sequence,shape_pt_lat,"
                "shape_pt_lon,shape_dist_traveled\nstraight,1,0,0,10\nstraight,2,0,0.01,20\n")
            (folder/"stop_times.txt").write_text("trip_id,stop_id,stop_sequence,shape_dist_traveled\n"
                "swapped,X,1,19\nswapped,Y,2,13\n")
            with Feed(folder) as feed:
                result = audit(feed,"swapped",100)
            first, second = result["stops"]
            self.assertIn("declared-reversal",second["flags"])
            self.assertIn("declared-off-shape",first["flags"])
            self.assertIn("declared-chainage-gap",first["flags"])
            self.assertAlmostEqual(first["declared"]["along_m"],1000.76,places=2)
            self.assertAlmostEqual(second["declared"]["fit_minus_declared_m"],222.39,places=2)
