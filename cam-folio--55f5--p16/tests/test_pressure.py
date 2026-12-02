import csv
import json
import math
from dataclasses import replace
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from motion import design, read_design
from pressure import pressure_check

ROOT = Path(__file__).resolve().parents[1]


def symmetric(law, q, span):
    nominal = json.loads((ROOT/"examples/between-rows.json").read_text())
    for idx,entry in enumerate(nominal["segments"]):
        if idx % 2 == 0:
            entry.update(law=law,span_deg=span)
        else:
            entry["span_deg"] = 180-span
        entry["end_mm"] = 40*q if idx < 2 else 0
    return design(nominal)


class PeakTests(unittest.TestCase):
    def test_archived_golden_reference(self):
        with (ROOT/"evidence/study/measurements.csv").open() as stream:
            cases = [r for r in csv.DictReader(stream) if r["method"] == "midpoint"]
        for r in cases:
            q, span = float(r["ratio"]), float(r["span_deg"])
            report = pressure_check(symmetric(r["law"],q,span))
            rise, _, back, _ = report["segments"]
            self.assertAlmostEqual(rise["signed_pressure_deg"],float(r["ref_pressure_deg"]),places=11)
            self.assertAlmostEqual(rise["phase"],float(r["ref_phase"]),delta=2e-8)
            self.assertEqual(rise["signed_pressure_deg"],-back["signed_pressure_deg"])
            self.assertAlmostEqual(rise["phase"]+back["phase"],1)

    def test_harmonic_closed_form(self):
        for q,span in ((.02,136),(2.3,75),(15,39),(20000,12),(.0000001,151)):
            witness = pressure_check(symmetric("harmonic",q,span))["peak"]
            phase = math.acos(q/(2+q))/math.pi
            exact = math.degrees(math.atan(math.pi*q/(2*math.radians(span)*math.sqrt(1+q))))
            self.assertAlmostEqual(witness["phase"],phase,delta=1e-12)
            self.assertAlmostEqual(witness["signed_pressure_deg"],exact,delta=1e-12)

    def test_between_grid_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"cam"
            cli = subprocess.run([sys.executable,"-B",str(ROOT/"camfolio.py"),
                                  str(ROOT/"examples/between-rows.json"),"--out",str(out),
                                  "--step","30","--fail-on-risk"],capture_output=True,text=True)
            self.assertEqual(cli.returncode,3,cli.stderr)
            report = json.loads((out/"report.json").read_text())
            self.assertEqual(report["rows_above_pressure_limit"],0)
            self.assertEqual(report["rows_at_local_offset_risk"],0)
            self.assertTrue(report["segment_pressure_analysis"]["pressure_limit_exceeded"])
            self.assertIn("Refined pressure limit exceeded",cli.stdout)

    def test_sizing_on_both_sides(self):
        for spec in (read_design(ROOT/"examples/metu-pressure.json"),
                     read_design(ROOT/"examples/index-wheel.json"),
                     read_design(ROOT/"examples/between-rows.json")):
            bound = pressure_check(spec)["pressure_only_base_radius"]["lower_bound_mm"]
            self.assertGreater(bound,0)
            for margin,expected in ((-.0001,True),(.0001,False)):
                changed = replace(spec,base=bound+margin)
                self.assertEqual(pressure_check(changed)["pressure_limit_exceeded"],expected)
        bound = pressure_check(read_design(ROOT/"examples/metu-pressure.json"))["pressure_only_base_radius"]
        self.assertAlmostEqual(bound["lower_bound_mm"],50.36788546,places=7)

    def test_limit_endpoints_and_numeric_range(self):
        spec = symmetric("harmonic",1,90)
        for limit,status in ((0.,"no_finite_radius_at_zero_limit"),(90.,"no_positive_lower_bound"),
                             (1e-323,"outside_numeric_range")):
            info = pressure_check(replace(spec,limit=limit))["pressure_only_base_radius"]
            self.assertEqual(info["status"],status)
        rest = design(dict(name="dwell",base_radius_mm=3,roller_radius_mm=2,rpm=1,
                           pressure_limit_deg=0,segments=[dict(law="dwell",span_deg=360,end_mm=0)]))
        self.assertFalse(pressure_check(rest)["pressure_limit_exceeded"])

    def test_nonzero_lift_and_unequal_spans(self):
        obj = json.loads((ROOT/"examples/index-wheel.json").read_text())
        obj["segments"] = [dict(law="345",span_deg=100,end_mm=10),
                           dict(law="4567",span_deg=70,end_mm=30),
                           dict(law="cycloidal",span_deg=110,end_mm=8),
                           dict(law="harmonic",span_deg=80,end_mm=0)]
        spec = design(obj)
        extrema = pressure_check(spec)["segments"]
        for segment,witness in zip(spec.segments,extrema):
            lift, v, _, _ = segment.evaluate(witness["phase"])
            phi = math.degrees(math.atan2(v,spec.base+spec.roller+lift))
            self.assertAlmostEqual(phi,witness["signed_pressure_deg"],delta=1e-11)
