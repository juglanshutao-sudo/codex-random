import copy
import json
import random
import tempfile
import unittest
from pathlib import Path
from sightline import ROOT, experiment, load_route, peg_reading


class SightlineTest(unittest.TestCase):
    def setUp(self):
        self.route=load_route(ROOT/"data/route.json")

    def project(self, cfg):
        rows,_,_=experiment(cfg,random.Random(19),0)
        return {(r["layout"],r["mode"]): r["end_error_mm"] for r in rows}

    def test_two_stations(self):
        r=copy.deepcopy(self.route)
        for k in ("span_m","direction_gap_mm_per_m","instrument_heights_m"):
            r[k]=r[k][:2]
        r["elevations_m"]=r["elevations_m"][:3]
        r["layouts"]={k:v[:2] for k,v in r["layouts"].items()}
        r["calibration_stations"]=[1,2]
        for cs,gap,route,station in (([.1,.05],0,1,0),([.1,.1],0,0,0),([.1,.05],.02,1.8,.8)):
            r["slope_mm_per_m"]=cs
            r["direction_gap_mm_per_m"]=[gap]*2
            values=self.project(r)
            self.assertAlmostEqual(values["station","raw"],station,places=7)
            self.assertAlmostEqual(values["route","raw"],route,places=7)
            self.assertAlmostEqual(values["route","first"],route,places=7)
            self.assertAlmostEqual(values["route","interpolated"],station,places=7)

    def test_calibration_from_readings(self):
        est,rows=peg_reading(self.route["peg"],-.17,0,[0]*4)
        self.assertAlmostEqual(est,-.17,places=8)
        self.assertEqual([r["ds_m"] for r in rows],[0,-30])

    def test_equal_leverage(self):
        self.route["peg"]["distance_pairs_m"]=[[20,20],[20,20]]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.json"; p.write_text(json.dumps(self.route))
            with self.assertRaisesRegex(ValueError,"无法识别"):
                load_route(p)

    def test_shared_noise(self):
        a,stations,_=experiment(self.route,random.Random(5),.2)
        grouped={r["layout"]:r["end_error_mm"] for r in a if r["mode"]=="raw"}
        self.assertAlmostEqual(grouped["route"]-grouped["station"],1.5,places=8)
        self.assertEqual(len(stations),18)

    def test_nonlinear_gap(self):
        self.route["slope_mm_per_m"]=[.1,.2,.2,.2,.2,-.025]
        self.assertGreater(abs(self.project(self.route)["offset","interpolated"]),1.)


if __name__=="__main__":
    unittest.main()
