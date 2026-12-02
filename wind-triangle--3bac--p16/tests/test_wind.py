import csv
import io
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "wind.py"), *map(str, args)],
                          capture_output=True, text=True, cwd=ROOT)


def success(*args):
    run = cli(*args)
    if run.returncode:
        raise AssertionError(run.stderr)
    return list(csv.DictReader(io.StringIO(run.stdout)))


class TriangleTests(unittest.TestCase):
    def test_cross_current_and_calms(self):
        cross, ground_calm, apparent_calm, port = success(
            "recover", "examples/tidal-leg.csv", "--unit", "kn")
        self.assertEqual(float(cross["ground_speed_kn"]), 5)
        self.assertAlmostEqual(float(cross["ground_from_deg"]), 323.130102354)
        self.assertEqual(float(cross["water_speed_kn"]), 2)
        self.assertEqual(float(cross["water_from_deg"]), 0)
        self.assertEqual(ground_calm["ground_from_deg"], "")
        self.assertEqual(float(ground_calm["ground_speed_kn"]), 0)
        self.assertEqual(apparent_calm["replay_awa_deg"], "")
        self.assertEqual(float(apparent_calm["ground_from_deg"]), 270)
        self.assertEqual(port["water_basis"], "ctw_missing")
        assumed = success("recover", "examples/tidal-leg.csv", "--unit", "kn",
                          "--assume-water-along-heading")[-1]
        self.assertEqual(assumed["water_basis"], "heading_assumed")

    def test_published_table_a2(self):
        # (COG,SOG,heading,vane angle,AWS, true direction, true speed);
        # Smith et al., Table A2. Values rounded to 0.1. WMO north=360, calm=0.
        cases = [
            (0,0,0,90,5,90,5), (0,0,90,90,5,180,5), (0,5,0,360,5,None,0),
            (0,5,0,0,0,180,5), (180,5,180,180,5,360,10),
            (90,5,90,90,5,225,7.1), (90,5,45,135,5,225,7.1),
            (225,5,225,270,5,90,7.1), (270,3,270,90,4,36.9,5),
            (0,0,0,0,0,None,0),
        ]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reference.csv"
            with path.open("w", newline="") as out:
                writer = csv.writer(out)
                writer.writerow("sample source cog_deg sog heading_deg awa_deg aws".split())
                for i, case in enumerate(cases):
                    writer.writerow((i+1, "Smith Table A2", *case[:5]))
            results = success("recover", path, "--unit", "m/s")
        for r, case in zip(results, cases):
            self.assertAlmostEqual(float(r["ground_speed_kn"])*1852/3600, case[6], delta=.05)
            if case[5] is None:
                self.assertEqual(r["ground_from_deg"], "")
            else:
                self.assertAlmostEqual((float(r["ground_from_deg"])-case[5]+180)%360-180, 0, delta=.05)

    def test_independent_forward_and_recover(self):
        # Independent EN dot products onto heading and starboard axes. Work in m/s.
        rng = random.Random(713)
        with tempfile.TemporaryDirectory() as temp:
            for positive in ("port", "starboard"):
                for sense in ("from", "to"):
                    expected = []
                    path = Path(temp) / "frames.csv"
                    with path.open("w", newline="") as out:
                        wr = csv.writer(out)
                        wr.writerow("sample source heading_deg cog_deg sog awa_deg aws".split())
                        for i in range(80):
                            east, north = rng.uniform(-18,18), rng.uniform(-18,18)
                            h, c, v = rng.uniform(0,360), rng.uniform(0,360), rng.uniform(0,9)
                            ce, cn = math.sin(math.radians(c)), math.cos(math.radians(c))
                            de, dn = east-v*ce, north-v*cn
                            axis = math.radians(h+12)
                            fwd = de*math.sin(axis) + dn*math.cos(axis)
                            stb = de*math.cos(axis) - dn*math.sin(axis)
                            if sense == "from":
                                fwd, stb = -fwd, -stb
                            angle = math.degrees(math.atan2(stb if positive=="starboard" else -stb, fwd))
                            wr.writerow([i, "generated", h, c, v, angle, math.hypot(de,dn)])
                            expected.append((east,north,angle))
                    trace = Path(temp) / "trace.csv"
                    run = cli("recover", path, "--unit", "m/s", "--positive", positive,
                              "--sense", sense, "--vane-zero-deg", "12", "-o", trace)
                    self.assertEqual(run.returncode, 0, run.stderr)
                    for row, (east,north,a) in zip(success("project",trace), expected, strict=True):
                        self.assertAlmostEqual(float(row["ground_east_kn"])*1852/3600, east)
                        self.assertAlmostEqual(float(row["ground_north_kn"])*1852/3600, north)
                        self.assertAlmostEqual(float(row["projected_awa_deg"]), a)
                        self.assertAlmostEqual(float(row["projected_aws"]), float(row["aws"]))

    def test_reported_vector_and_wrap(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "comparison.csv"
            path.write_text("sample,source,heading_deg,cog_deg,sog,awa_deg,aws,reported_from_deg,reported_speed\n"
                            "wrap,s,0,,0,359,5,1,5\n"
                            "orthogonal,s,0,,0,0,4,90,3\n"
                            "calm,s,0,,0,,0,90,0\n"
                            "unknown speed,s,0,,0,5,3,4,\n"
                            "unknown angle,s,0,,0,5,3,,2\n")
            wrap, perp, calm, angle, speed = success("recover", path, "--unit", "kn")
            self.assertAlmostEqual(float(wrap["reported_direction_delta_deg"]), -2)
            self.assertAlmostEqual(float(perp["reported_vector_error_kn"]), 5)
            self.assertAlmostEqual(float(perp["reported_speed_delta_kn"]), 1)
            self.assertEqual(calm["reported_direction_delta_deg"], "")
            self.assertEqual(float(calm["reported_vector_error_kn"]), 0)
            self.assertEqual(angle["reported_speed_delta_kn"], "")
            self.assertAlmostEqual(float(angle["reported_direction_delta_deg"]), 1)
            self.assertEqual(speed["reported_direction_delta_deg"], "")
            self.assertEqual(speed["reported_vector_error_kn"], "")

    def test_measured_log_comparison(self):
        trace = success("recover", "examples/lasker.csv", "--unit", "m/s")
        self.assertEqual(len(trace), 10)
        for r in trace:
            heading = math.radians(float(r["reported_from_deg"]))
            speed = float(r["reported_speed"])*3600/1852
            east_error = float(r["ground_east_kn"]) + speed*math.sin(heading)
            north_error = float(r["ground_north_kn"]) + speed*math.cos(heading)
            self.assertAlmostEqual(float(r["reported_vector_error_kn"]),
                                   math.hypot(east_error,north_error))
            self.assertEqual(r["water_speed_kn"], "")
            self.assertEqual(r["source"], "FSU SAMOS WTEG")

    def test_bad_input_preserves_destination(self):
        header = "sample,source,heading_deg,cog_deg,sog,awa_deg,aws"
        bad = ("x,s,0,0,1,0,NaN", "x,s,0,0,-1,0,2", "x,s,,90,1,0,2",
               "x,s,90,,1,0,2", "x,s,0,3600,1,0,2", "x,s,90,90,1,,2",
               "x,s,0,0,1,0,2,extra", "x,,0,0,1,0,2", 'x,"open quote')
        with tempfile.TemporaryDirectory() as temp:
            inp, out = Path(temp)/"in.csv", Path(temp)/"out.csv"
            out.write_text("previous result")
            for line in bad:
                inp.write_text(header+"\nvalid,s,0,0,1,0,2\n"+line+"\n")
                run = cli("recover",inp,"--unit","kn","-o",out)
                self.assertEqual(run.returncode, 2, line)
                self.assertEqual(out.read_text(), "previous result")
                self.assertFalse(run.stdout)
            inp.write_text(header+"\n")
            self.assertEqual(cli("recover", inp, "--unit","kn").returncode,2)
            self.assertIn("different from the input", cli("recover",inp,"--unit","kn","-o",inp).stderr)

    def test_saved_projections_ground_and_water(self):
        with tempfile.TemporaryDirectory() as temp:
            trace = Path(temp)/"trace.csv"
            self.assertEqual(cli("recover", "examples/tidal-leg.csv", "--assume-water-along-heading",
                                 "--unit","kn","-o",trace).returncode, 0)
            for frame in ("ground", "water"):
                for r in success("project",trace,"--frame",frame):
                    self.assertEqual(r["source"], "worked triangles")
                    if r["water_basis"] == "unavailable" and frame == "water":
                        self.assertEqual(r["projected_aws"], "")
                    else:
                        self.assertAlmostEqual(float(r["projected_aws"]),float(r["aws"]))
                        if r["awa_deg"]:
                            self.assertAlmostEqual(float(r["projected_awa_deg"]),float(r["awa_deg"]))
                        else:
                            self.assertEqual(r["projected_awa_deg"], "")

if __name__ == "__main__":
    unittest.main()
