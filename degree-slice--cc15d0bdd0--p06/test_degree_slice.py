import contextlib
import csv
import io
import json
import math
import random
import unittest
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import degree_slice as ds


class MathTests(unittest.TestCase):
    def test_crossings_by_independent_midpoint_quadrature(self):
        rng = random.Random(31415)
        cases = [(4,24), (0,8), (11,18), (21,24), (10,20), (4,16), (12,27)]
        cases += [tuple(sorted([rng.uniform(-10,32),rng.uniform(-10,32)])) for _ in range(16)]
        for lo, hi in cases:
            for method in ("triangle", "sine"):
                n = 8192
                values = []
                for j in range(n):
                    phase = (j+.5)/n
                    fraction = 1-abs(2*phase-1) if method == "triangle" else (1-math.cos(2*math.pi*phase))/2
                    t = lo + (hi-lo)*fraction
                    values.append(max(0,min(t,20)-10))
                self.assertAlmostEqual(ds.estimate(lo,hi,10,20,method),sum(values)/n,delta=2e-6)

    def test_constant_and_equal_boundaries(self):
        for t,value in [(4,0),(10,0),(17,7),(20,10),(24,10)]:
            for method in ("sine","triangle"):
                self.assertEqual(ds.estimate(t,t,10,20,method),value)
            self.assertEqual(ds.segment(t,t,10,20),value)

    def test_hourly_split_before_clipping(self):
        # 8 to 24 reaches the thresholds at 1/8 and 3/4.
        self.assertAlmostEqual(ds.segment(8,24,10,20), (3/4-1/8)*5+(1-3/4)*10)
        self.assertAlmostEqual(ds.segment(24,8,10,20), 5.625)
        self.assertAlmostEqual(ds.segment(20,10,10,20), 5)

    def test_unit_conversion_and_symmetric_curves(self):
        for model in ("triangle", "sine"):
            self.assertAlmostEqual(ds.estimate(0,30,10,20,model),5)
            c = ds.estimate(4,24,10,20,model)
            f = ds.estimate(39.2,75.2,50,68,model)
            self.assertAlmostEqual(f,1.8*c)


class WorkflowTests(unittest.TestCase):
    def test_actual_station_pairing_and_outputs(self):
        with TemporaryDirectory(dir=".") as folder:
            out = Path(folder)
            with contextlib.redirect_stdout(io.StringIO()):
                ds.main(["--daily","examples/daily.csv","--hourly","examples/hourly.csv","--lower","10",
                         "--upper","20","--unit","C","--output-unit","F","--csv",str(out/"d"),
                         "--json",str(out/"s")])
            summary = json.loads((out/"s").read_text())
            with (out/"d").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows),14)
            self.assertEqual(summary["paired_days"],13)
            gap = rows[5]
            self.assertEqual((gap["date"],gap["hourly"],gap["missing_points"],gap["covered_hours"]),
                             ("2024-05-06","","22","22"))
            self.assertAlmostEqual(summary["subtotals"]["hourly"],69.06242938145111*1.8)
            self.assertAlmostEqual(summary["paired_bias"]["triangle"],-3.1795033627087435*1.8)
            self.assertEqual(float(gap["hourly_subtotal"]),float(rows[4]["hourly_subtotal"]))

    def test_missing_midnight_and_daily_row(self):
        start = datetime(2024,5,1)
        hourly = {start + h*ds.HOUR: 17.0 for h in range(73) if h != 24}
        a = start.date()
        daily = {a:(10,20), a+2*ds.DAY:(None,20)}
        rows,summary = ds.evaluate(daily,hourly,a,a+2*ds.DAY,10,20,"C","C")
        self.assertEqual([r["covered_hours"] for r in rows],[23,23,24])
        self.assertEqual([r["missing_points"] for r in rows],["24","00",""])
        self.assertEqual([r["hourly"] for r in rows],[None,None,7])
        self.assertEqual(summary["paired_days"],0)
        self.assertIsNone(summary["paired_bias"]["triangle"])
        self.assertEqual([r["triangle"] for r in rows],[5,None,None])

    def test_hourly_only_does_not_append_terminal_day(self):
        hourly = ds.read_csv(Path("examples/hourly.csv"),hourly=True)
        first,last = ds.coverage_range({},hourly)
        self.assertEqual((first,last),(date(2024,5,1),date(2024,5,14)))
        rows,summary = ds.evaluate(None,hourly,first,last,10,20,"C","C")
        self.assertEqual(rows[0]["extrema_source"],"hourly_extrema")
        self.assertEqual(summary["valid_days"],{"triangle":13,"sine":13,"hourly":13})

    def test_no_observation_and_zero_heat_have_distinct_totals(self):
        a = date(2024,5,1)
        _, result = ds.evaluate({a:(2,3)}, {}, a, a, 10,20,"C","C")
        self.assertEqual(result["subtotals"]["triangle"],0)
        self.assertIsNone(result["subtotals"]["hourly"])

    def test_refuses_corrupt_data_with_source_row(self):
        with TemporaryDirectory(dir=".") as folder:
            p = Path(folder)/"bad.csv"
            for data, hourly in [
                ("date,tmin,tmax\n2024-02-30,0,5\n",False),
                ("date,tmin,tmax\n2024-01-01,2,1\n",False),
                ("time,temp\n2024-01-01T03:15,12\n",True),
                ("time,temp\n2024-01-01T03:00Z,12\n",True),
                ("time,temp\n2024-01-01T03:00,nan\n",True),
                ("date,tmin,tmax\n2024-01-01,99\n",False),
                ("date,tmin,tmax\n2024-01-01,5,9\n2024-01-01,5,9\n",False),
            ]:
                p.write_text(data)
                with self.assertRaisesRegex(ValueError, "bad.csv:[23]"):
                    ds.read_csv(p,hourly)


if __name__ == "__main__":
    unittest.main(verbosity=2)
