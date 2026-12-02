import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from specimens import write_slice

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "cf_seams.py"
class SeamTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
    def shard(self, name, *args, **kwargs):
        path = self.dir / name
        write_slice(path, *args, **kwargs)
        return path
    def scan(self,*paths,code=0,options=()):
        report = self.dir / "report.json"
        p = subprocess.run([sys.executable, str(SCRIPT), *options, "--json", str(report), *map(str,paths)],
                           capture_output=True,text=True)
        self.assertEqual(p.returncode,code,p.stderr+p.stdout)
        return json.loads(report.read_text())
    def test_normalized_order_and_shared_edges(self):
        a=self.shard("z.nc",[12,36],[[0,24],[24,48]])
        b=self.shard("a.nc",[1.5],[[1,2]],units="days since 2001-01-02",fmt="NETCDF4")
        result=self.scan(b,a)
        self.assertEqual(result["safe_order"],[[str(a),0],[str(a),1],[str(b),0]])
        self.assertEqual(result,self.scan(a,b))
    def test_nested_three_sources_gap_and_duplicates(self):
        a=self.shard("a.nc",[5,12],[[0,10],[11,13]])
        b=self.shard("b.nc",[5],[[2,8]])
        c=self.shard("c.nc",[4],[[3,6]])
        r=self.scan(a,b,c,code=1)
        g=r["groups"][0]
        self.assertEqual([len(i["sources"]) for i in g["coverage"] if i["kind"]=="overlap"],[2,3,2])
        gap=next(i for i in g["coverage"] if i["kind"]=="gap")
        self.assertEqual([gap["left_sources"],gap["right_sources"]],[[[str(a),0]],[[str(a),1]]])
        self.assertEqual(g["duplicates"][0]["sources"],[[str(a),0],[str(b),0]])
        self.assertIsNone(r["safe_order"])
    def test_non_gregorian_and_reversed(self):
        a=self.shard("a.nc",[1.5,0.5],[[2,1],[1,0]],units="days since 2000-02-29",calendar="360_day")
        b=self.shard("b.nc",[12],[[0,24]],units="hours since 2000-03-01",calendar="360_day")
        r=self.scan(a,b)
        self.assertEqual(r["safe_order"],[[str(a),1],[str(a),0],[str(b),0]])
        self.assertTrue(r["groups"][0]["rows"][1]["time"].startswith("2000-02-30"))
    def test_irregular_points_and_expected_step(self):
        a=self.shard("a.nc",[0,1,3],calendar="365_day")
        r=self.scan(a); self.assertEqual(r["groups"][0]["coverage"],[])
        self.assertEqual([i["seconds"] for i in r["groups"][0]["spacing"]],[3600,7200])
        r=self.scan(a,code=1,options=("--step-seconds","3600"))
        self.assertEqual(r["groups"][0]["spacing"][-1]["missing_grid_points"],1)
    def test_bad_bounds_and_good_file_partial_result(self):
        a=self.shard("a.nc",[5],[[0,3]])
        b=self.shard("b.nc",[0])
        r=self.scan(a,b,code=2)
        self.assertEqual(r["errors"][0]["file"],str(a))
        self.assertEqual(len(r["groups"][0]["rows"]),1)
        self.assertIsNone(r["safe_order"])
    def test_incompatible_calendars_and_mixed_bounds(self):
        a=self.shard("a.nc",[1],[[0,2]])
        b=self.shard("b.nc",[4])
        c=self.shard("c.nc",[4],calendar="noleap")
        r=self.scan(a,b,c,code=1)
        self.assertEqual(len(r["groups"]),2)
        self.assertIn("mixed_bounds",next(g for g in r["groups"] if g["calendar"]=="proleptic_gregorian")["issues"])
        self.assertIn("incomparable_calendars",r["issues"])
    def test_timezone_spelling_and_offset_range(self):
        for suffix in (" UTCish","+72:85"," Europe/London"):
            with self.subTest(suffix=suffix):
                a=self.shard("bad.nc",[0],units="hours since 2001-01-01 00:00:00"+suffix)
                self.scan(a,code=2)
        a=self.shard("a.nc",[0],units="hours since 2001-01-01 05:30:00+05:30")
        b=self.shard("b.nc",[0])
        r=self.scan(a,b,code=1)
        self.assertEqual(len(r["groups"][0]["duplicates"]),1)
    def test_noleap_crosses_february_as_alias(self):
        a=self.shard("a.nc",[0],units="days since 2000-02-28",calendar="noleap")
        b=self.shard("b.nc",[0],units="days since 2000-03-01",calendar="365_day")
        r=self.scan(a,b,options=("--step-seconds","86400"))
        self.assertEqual(len(r["groups"]),1)
    def test_explicit_time_name_and_microsecond_precision(self):
        a=self.shard("a.nc",[0.25],variable="clock",units="seconds since 2010-01-01 00:00:00.500000")
        b=self.shard("b.nc",[750001],variable="clock",units="microseconds since 2010-01-01")
        r=self.scan(a,b,options=("--time","clock","--step-seconds","0.000001"))
        self.assertTrue(r["groups"][0]["rows"][0]["time"].endswith("00.750000"))
    def test_custom_calendar_and_climatology_require_interpretation(self):
        from netCDF4 import Dataset
        a=self.shard("a.nc",[0],calendar="utc")
        self.scan(a,code=2)
        b=self.shard("b.nc",[0])
        with Dataset(b,"r+") as f:
            f["time"].climatology="season_bounds"
        self.scan(b,code=2)
    def test_monotonicity_and_missing_values(self):
        a=self.shard("a.nc",[1,3,2])
        b=self.shard("b.nc",[float("nan")])
        r=self.scan(a,b,code=2)
        self.assertEqual(len(r["errors"]),2)
    def test_input_cannot_be_overwritten_by_report(self):
        a=self.shard("a.nc",[0])
        orig=a.read_bytes()
        p=subprocess.run([sys.executable,str(SCRIPT),"--json",str(a),str(a)],capture_output=True)
        self.assertEqual(p.returncode,2)
        self.assertEqual(a.read_bytes(),orig)
if __name__=="__main__":
    unittest.main(verbosity=2)
