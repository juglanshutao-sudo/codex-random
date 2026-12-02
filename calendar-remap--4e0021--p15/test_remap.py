from contextlib import redirect_stdout, redirect_stderr
from fractions import Fraction as F
from io import StringIO
import json
from math import lcm
from pathlib import Path
import random
import tempfile
import unittest

import numpy as np
from scipy.io import netcdf_file

from calendar_axis import axis_units, canonical, first, regular
from calendar_remap import FILL, main
from cell_trace import explain
from boundary_study import study
from make_example import make
from transfer import remap


class TransferTests(unittest.TestCase):
    def test_leap_rules_and_epoch(self):
        for year, length in [(1900,365),(2000,366),(2100,365)]:
            self.assertEqual(len(regular("proleptic_gregorian", year, year, "daily")), length)
        self.assertEqual(canonical("366_day"), "all_leap")
        self.assertEqual(axis_units("hours since 2000-02-30T12:30:00Z","360_day"),
                         (first("360_day",2000)+59+F(25,48),24))
        with self.assertRaisesRegex(ValueError,"invalid epoch"):
            axis_units("hours since 2001-02-29","noleap")

    def test_constant_and_pulse(self):
        src = regular("360_day",2000,2000,"daily")
        dst = regular("all_leap",2000,2000,"daily")
        for method, values, expectation in [
            ("mean",[2]*360,[F(2)]*366),
            ("sum",[1]*360,[F(60,61)]*366),
            ("sum",[0]*59+[61]+[0]*300,[0]*59+[1,60]+[0]*305),
        ]:
            rows, budget = remap("360_day",src,values,method,"all_leap",dst)
            self.assertEqual([r[0] for r in rows],expectation)
            self.assertEqual(budget[2000]["allocated"], budget[2000]["input"])

    def test_crossing_years_and_contributor_deduplication(self):
        # The source cell spends 1 source day before Jan 1 and 2 after it.
        a,b = first("360_day",2000),first("proleptic_gregorian",2000)
        src, dst = [(a-1,a+2)], [(b-2,b+3)]
        rows, budget = remap("360_day",src,[15],"sum","proleptic_gregorian",dst)
        self.assertEqual(rows[0],(None,15,(F(365,360)+2*F(366,360))/5,1))
        self.assertEqual([budget[y]["allocated"] for y in (1999,2000)],[5,10])
        result, budget = remap("360_day",src,[280],"mean","proleptic_gregorian",dst)
        self.assertEqual(result[0][1],280)
        self.assertEqual(budget[1999]["input"], F(280*365,360))

    def test_trace_partial_means_and_cross_year_weights(self):
        base = first("360_day",2000)
        src = [(base+a,base+a+1) for a in (-1,0,1)]
        dst = [(base-1,base+3)]
        vals = [2,5,None]
        trace = {0:[]}
        rows,_=remap("360_day",src,vals,"mean","360_day",dst,trace=trace)
        c=explain(trace,"360_day",src,vals,"mean","360_day",dst,rows,"K")["cells"][0]
        self.assertEqual(c["known_component"],"7/2")
        self.assertIsNone(c["strict_value"])
        self.assertEqual(c["coverage"],"1/2")
        self.assertEqual(c["missing_source_target_days"],"1")
        self.assertEqual(c["gap_target_days"],"1")
        self.assertEqual([x["year"] for x in c["intersections"]],[1999,2000,2000])
        self.assertEqual([x["weight"] for x in c["intersections"]],["1/2","1/2",None])
        self.assertEqual([x["contribution"] for x in c["intersections"]],["1","5/2",None])

    def test_pulse_month_boundary_comparison(self):
        identity=study("noleap","noleap",2001)
        self.assertEqual(identity["pulses_with_any_amount_outside_named_month"],0)
        leap=study("360_day","proleptic_gregorian",2000)
        self.assertEqual(leap["pulses_with_any_amount_outside_named_month"],9)
        self.assertEqual(leap["first_worst_outside_month_fraction"],"60/61")

    def test_irregular_against_independent_integer_tick_oracle(self):
        rng = random.Random(0x20261201)
        for source, ns, target, nt in [
            ("360_day",360,"noleap",365), ("all_leap",366,"360_day",360),
            ("noleap",365,"all_leap",366), ("360_day",360,"360_day",360)
        ]:
            clock = lcm(ns,nt)
            def bins(n):
                cuts = sorted({0,n,*rng.sample(range(1,n),23)})
                return [(a,b) for a,b in zip(cuts,cuts[1:]) if rng.random() > .2]
            sb,tb = bins(ns), bins(nt)
            vals = [None if i%5 == 0 else F(rng.randrange(-18,19),7) for i in range(len(sb))]
            start = first(source,2000)
            end = first(target,2000)
            for method in ("sum","mean"):
                rows, budget = remap(source,[(a+start,b+start) for a,b in sb],vals,method,
                                     target,[(a+end,b+end) for a,b in tb])
                want_total = F(0)
                for (a,b), row in zip(tb,rows):
                    known, count, total = 0,0,F(0)
                    for (x,y), v in zip(sb,vals):
                        ticks = max(0,min(b*clock//nt,y*clock//ns)-max(a*clock//nt,x*clock//ns))
                        if v is None or not ticks:
                            continue
                        known += ticks
                        count += 1
                        total += v*F(ticks,(y-x)*clock//ns) if method=="sum" else v*ticks
                    coverage = F(known,(b-a)*clock//nt)
                    observed = (total/known if method=="mean" else total) if known else None
                    self.assertEqual(row,(observed if coverage==1 else None, observed,coverage,count))
                    want_total += total if method=="sum" else total*F(nt,clock)
                self.assertEqual(budget[2000]["allocated"],want_total)
                self.assertEqual(budget[2000]["outside"],budget[2000]["input"]-want_total)


class FileTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name)
        self.source,self.out=self.path/"source.nc",self.path/"out"
        make(self.source)

    def run_cli(self,var="rain",args=None):
        if args is None:
            args=["--calendar","proleptic_gregorian","--years","2000","2000"]
        main([str(self.source),var,*args,"--out",str(self.out)])

    def check_error(self,phrase,**kwargs):
        err = StringIO()
        with redirect_stderr(err), self.assertRaises(SystemExit) as failure:
            self.run_cli(**kwargs)
        self.assertEqual(failure.exception.code,2)
        self.assertIn(phrase,err.getvalue())

    def test_delivered_and_reopened(self):
        with redirect_stdout(StringIO()):
            self.run_cli()
        data = json.loads((self.out/"budget.json").read_text())
        self.assertEqual((data["full"],data["partial"],data["empty"]),(361,3,2))
        self.assertEqual(data["export_check"]["measured_from_netcdf"],127.)
        with netcdf_file(self.out/"series.nc","r",mmap=False) as n:
            v = n.variables
            self.assertEqual(list(v["rain"][:][59:61]),[1.,60.])
            self.assertEqual(v["time"].calendar,b"proleptic_gregorian")
            cov = v["coverage"][:].copy()
            self.assertTrue(np.all(v["rain"][:][cov<1]==FILL))
            self.assertTrue(np.all(v["known_component"][:][cov==0]==FILL))
        self.check_error("already exists")

    def test_requested_trace_indices_and_holes(self):
        self.check_error("trace index outside",args=["--calendar","all_leap","--years","2000","2000","--trace","366"])
        self.assertFalse(self.out.exists())
        with redirect_stdout(StringIO()):
            self.run_cli(args=["--calendar","all_leap","--years","2000","2000","--trace","59","60","132","183"])
        cells=json.loads((self.out/"trace.json").read_text())["cells"]
        self.assertEqual([c["known_component"] for c in cells],["1","60","0",None])
        pulse=[p for c in cells[:2] for p in c["intersections"] if p["source_index"]==59]
        self.assertEqual([p["weight"] for p in pulse],["1/61","60/61"])
        self.assertEqual(cells[2]["gap_target_days"],"5/6")
        self.assertEqual(cells[3]["missing_source_target_days"],"1")
        self.assertEqual(pulse[0]["source_bounds"],[{"year":2000,"days_since_january_1":"59"},
                                                   {"year":2000,"days_since_january_1":"60"}])

    def test_custom_grid_outside_and_missing(self):
        grid = self.path/"grid.nc"
        with netcdf_file(grid,"w") as n:
            n.createDimension("time",3)
            n.createDimension("nv",2)
            t=n.createVariable("time","d",("time",))
            t.units,t.calendar,t.bounds="hours since 2000-01-01","360_day","edges"
            t[:]=[59.5*24,131*24,181*24]
            e=n.createVariable("edges","d",("time","nv"))
            e[:]=np.array([[59,60],[130,132],[180,182]])*24
        with redirect_stdout(StringIO()):
            self.run_cli(args=["--grid",str(grid)])
        q=json.loads((self.out/"budget.json").read_text())
        self.assertEqual((q["full"],q["partial"],q["empty"]),(1,1,1))
        self.assertEqual(q["annual"]["2000"]["outside"],66.)
        with netcdf_file(self.out/"series.nc","r",mmap=False) as n:
            self.assertEqual(list(n.variables["coverage"][:]),[1,.5,0])
            self.assertEqual(list(n.variables["known_component"][:]),[61.,0.,FILL])

    def test_reopen_subnanosecond_custom_grid(self):
        fine = self.path/"fine.nc"
        with netcdf_file(fine, "w") as n:
            n.createDimension("time",2)
            n.createDimension("nv",2)
            t=n.createVariable("time","d",("time",))
            t.units,t.calendar,t.bounds="seconds since 2001-12-30","360_day","edges"
            t[:]=[5e-11,1.5e-10]
            n.createVariable("edges","d",("time","nv"))[:] = [[0,1e-10],[1e-10,2e-10]]
            v=n.createVariable("rain","d",("time",))
            v.units,v.cell_methods="mm","time: sum"
            v[:]=[4,9]
        self.source=fine
        with redirect_stdout(StringIO()):
            self.run_cli(args=["--grid",str(fine)])
            self.source=self.out/"series.nc"
            self.out=self.path/"second-pass"
            self.run_cli(args=["--grid",str(self.source)])
        with netcdf_file(self.out/"series.nc","r",mmap=False) as n:
            self.assertEqual(n.variables["time"].units,b"seconds since 2001-12-30")
            self.assertEqual(n.variables["time"][:].tolist(),[5e-11,1.5e-10])
            self.assertEqual(n.variables["time_bounds"][:].tolist(),[[0,1e-10],[1e-10,2e-10]])
            self.assertEqual(n.variables["rain"][:].tolist(),[4,9])

    def test_invalid_cli_and_input_metadata(self):
        self.check_error("unsupported calendar",args=["--calendar","standard","--years","2000","2000"])
        self.check_error("is missing",var="unknown")
        with netcdf_file(self.source,"a",mmap=False) as n:
            n.variables["rain"].units="kg m-2 s-1"
        self.check_error("unsupported variable units")
        with netcdf_file(self.source,"a",mmap=False) as n:
            n.variables["time"].units="months since 2000-01-01"
        self.check_error("unsupported time units")
        self.assertFalse(self.out.exists())

    def test_invalid_bounds_and_packing(self):
        with netcdf_file(self.source,"a",mmap=False) as n:
            n.variables["time_bounds"][2,0]=1.25
        self.check_error("overlapping")
        with netcdf_file(self.source,"a",mmap=False) as n:
            n.variables["time_bounds"][2,0]=2
            n.variables["rain"].scale_factor=np.float32(2)
        self.check_error("packed")
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
