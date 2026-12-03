import hashlib
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

import column

DATA = Path("data")
REAL = DATA / "AQM00091765_2026010100.txt"
EXAMPLE = DATA / "metpy-example.txt"


def launch(path=EXAMPLE):
    with path.open() as f:
        return next(column.soundings(f))


def replace(row, start, end, value):
    return row[:start] + f"{value:>{end-start}}" + row[end:]


class ColumnTests(unittest.TestCase):
    def test_full_launch_real(self):
        self.assertEqual(hashlib.sha256(REAL.read_bytes()).hexdigest(),
                         "e18acb3fd1e7088b9b4f682304d2181a2513b7ae9c9903ff047c6e0d97ee4c9f")
        d = column.report(*launch(REAL), 1000, 500, 100)
        self.assertEqual((len(d["records"]), len(d["intervals"]), d["covered_hpa"]), (302, 91, 500))
        self.assertEqual(d["intervals"][0]["source_lines"], [4, 5])
        self.assertEqual(sum(r["p_hpa"] is None for r in d["records"]), 57)
        self.assertAlmostEqual(d["column_pw_mm"], 43.7496788426, 8)

    def test_independent_metpy(self):
        baseline = json.loads(Path("evidence/metpy-output.json").read_text())
        for path, top, name in [(EXAMPLE, 900, "documented_example"), (REAL, 500, "real_same_levels")]:
            d = column.report(*launch(path), 1000, top, 100)
            self.assertLess(abs(d["column_pw_mm"] / baseline[name]["pw_mm"] - 1), .001)

    def test_constant_ratio_both_bounds_inside(self):
        knots = [dict(p=p, r=.01, used_line=i, rows=[i]) for i, p in enumerate([1000, 900], 2)]
        slab, = column.partition(knots, 978, 912, 100)
        self.assertAlmostEqual(slab["pw_mm"], 66 / 9.80665)
        self.assertAlmostEqual(slab["top_edge"]["weight_at_upper"], .88)
        self.assertAlmostEqual(slab["bottom_edge"]["weight_at_upper"], .22)

    def test_linear_ratio_integral_additivity(self):
        h, rows = launch()
        a = column.report(h, rows, 990, 910, 100)
        b = column.report(h, rows, 990, 963, 100)
        c = column.report(h, rows, 963, 910, 100)
        self.assertAlmostEqual(a['column_pw_mm'], b['column_pw_mm'] + c['column_pw_mm'])

    def test_missing_no_bridge(self):
        d = column.report(*launch(DATA / "missing-middle.txt"), 990, 910, 100)
        self.assertEqual((d["status"], d["covered_hpa"], d["column_pw_mm"]), ("partial", 30, None))
        self.assertEqual([s["source_lines"] for s in d["intervals"] if s["kind"] == "gap"], [[3,4],[4,5]])
        self.assertIn("depression_removed_by_IGRA_QA", d["records"][2]["issues"])

    def test_duplicate_source_or_conflict(self):
        h, rows = launch()
        for value, expected in [(0,"complete"), (30,"uncovered")]:
            d = column.report(h, rows + [(5,replace(rows[1][1],34,39,value))],1000,900,100)
            self.assertEqual(d["status"], expected)
            self.assertTrue(d["records"][-1]["issues"])

    def test_sentinel_and_pressure_ranges(self):
        _, rows = launch()
        for start,end,val in [(9,15,0), (9,15,-9999), (9,15,150000), (22,27,-8888),
                              (34,39,-9999), (34,39,-5), (9,15,"abc")]:
            rec = column.parse_level(9, replace(rows[0][1],start,end,val))
            self.assertTrue(rec["issues"])
            self.assertIsNone(rec["ratio"])

    def test_spacing_full_bracket_even_when_clipped(self):
        d = column.report(*launch(), 980, 970, 49)
        self.assertEqual((d["status"],d["covered_hpa"], d["supported_pw_mm"]),("uncovered",0,None))
        self.assertEqual(d["intervals"][0]["reason"], "spacing_exceeds_limit")

    def test_missing_outside_edges_and_one_point(self):
        h, rows = launch()
        d = column.report(h, rows[:1], 1050, 890, 100)
        self.assertEqual(d['status'], 'uncovered')
        self.assertEqual(sum(s['bottom_hpa']-s['top_hpa'] for s in d['intervals']),160)
        for bottom, top in [(1100,1090),(800,700)]:
            d = column.report(h, rows, bottom, top, 100)
            self.assertEqual(len(d["intervals"]), 1)
            self.assertEqual(d["intervals"][0]["pw_mm"], None)

    def test_invalid_bounds_count_and_truncated_level(self):
        for lower,upper,gap in [(500,600,1), (500,-1,10), (math.inf,500,100),
                                (500,200,math.nan), (500,200,-10)]:
            with self.assertRaises(ValueError): column.partition([],lower,upper,gap)
        with self.assertRaisesRegex(ValueError,"NUMLEV"):
            list(column.soundings(io.StringIO(EXAMPLE.read_text().splitlines()[0])))
        self.assertIn("truncated_record",column.parse_level(1, launch()[1][0][1][:37])["issues"])

    def test_cli_outputs_and_errors(self):
        base = [sys.executable,"column.py","integrate",str(EXAMPLE),"--station","ZZM00000001",
                "--utc","2000-01-01T00","--bottom","1000","--top","900","--format","json"]
        proc = subprocess.run(base, capture_output=True, check=True)
        self.assertEqual(json.loads(proc.stdout)["status"],"complete")
        proc = subprocess.run(base + ["--station","other"],capture_output=True)
        self.assertEqual(proc.returncode,2)
        self.assertIn(b"station/hour not found",proc.stderr)


if __name__ == "__main__":
    unittest.main()
