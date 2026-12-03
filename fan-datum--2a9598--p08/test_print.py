import csv
import contextlib
import io
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from audit_bench import audit_bench, digital_measures
from audit_artifacts import audit
from bench import check_sheet, plan_code
from fan_datum import generate
from fan_geometry import Board, Spec
from fan_drawing import Drawing
from page_usage import measure_usage


class PrintTests(unittest.TestCase):
    def setUp(self):
        directory=TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root=Path(directory.name)
        self.job=self.root/"job"
        self.readings=self.root/"readings.csv"
        self.board=Board(Spec())
        with contextlib.redirect_stdout(io.StringIO()):
            generate(self.board,self.job)
        with (self.job/"bench-check.csv").open(newline="") as file:
            self.rows=list(csv.DictReader(file))

    def write_rows(self, rows):
        with self.readings.open("w",newline="") as file:
            writer=csv.DictWriter(file, fieldnames=self.rows[0])
            writer.writeheader()
            writer.writerows(rows)

    def check(self):
        return check_sheet(self.readings,self.board,Drawing(self.board).tiles,"0.2")

    def test_compact_page_coverage(self):
        stats=measure_usage(self.job/"a4-tiles.pdf")
        self.assertEqual(stats["pages"],3)
        self.assertEqual(stats["joins"],2)
        self.assertLess(stats["sheets"][-1]["trailing_blank_mm"],9)
        self.assertEqual([s["overlap_previous_mm"] for s in stats["sheets"]],[None,20,20])
        self.assertEqual(plan_code(Spec(treble=635)),plan_code(Spec(treble=635.0)))
        self.assertEqual(audit_bench(self.job)["checkpoints"],16)

    def test_readings_hold_remeasure_pass(self):
        self.write_rows(self.rows)
        self.assertEqual(self.check()["status"],"incomplete")
        measured=digital_measures(self.job)
        for row in self.rows:
            row["measured_mm"]=f"{measured[row['checkpoint']]:.4f}"
        by_id={r["checkpoint"]:r for r in self.rows}
        by_id["P2-Y"]["measured_mm"]="99.50"
        by_id["J2-L"]["measured_mm"]="50.42"
        self.write_rows(self.rows)
        report=self.check()
        self.assertEqual({r["checkpoint"] for r in report["failed"]},{"P2-Y","J2-L"})
        self.assertEqual(len(report["guidance"]),2)
        by_id["P2-Y"]["measured_mm"]="100.20"
        by_id["J2-L"]["measured_mm"]="49.80"
        self.write_rows(self.rows)
        self.assertEqual(self.check()["status"],"within_tolerance")

    def test_reject_invalid_sheets(self):
        for key,value in [("checkpoint","J99-L"),("target_mm","99"),("measured_mm","nan"),
                          ("measured_mm","1e309"),("plan_id","other")]:
            rows=[r.copy() for r in self.rows]
            rows[0][key]=value
            self.write_rows(rows)
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                self.check()
        for rows in [self.rows[1:],self.rows+[self.rows[0]]]:
            self.write_rows(rows)
            with self.assertRaises(ValueError):
                self.check()

    def test_cli_exit_codes_and_malformed_config(self):
        def cli(*args):
            return subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("fan_datum.py")),*args],
                                  capture_output=True,text=True)
        def check_cli():
            return cli("check-print","--spec",self.job/"spec.json","--readings",self.readings,"--tolerance-mm",".2")
        self.write_rows(self.rows)
        self.assertEqual(check_cli().returncode,3)
        self.rows[0]["measured_mm"]="101"
        self.write_rows(self.rows)
        self.assertEqual(check_cli().returncode,1)
        for row in self.rows:
            row["measured_mm"]=row["target_mm"]
        self.write_rows(self.rows)
        self.assertEqual(check_cli().returncode,0)
        self.rows[0]["target_mm"]="99"
        self.write_rows(self.rows)
        self.assertEqual(check_cli().returncode,2)
        for bad in ['{"bass": 850, "bass": 851}', '{"bass":'+'9'*400+'}']:
            path=self.root/"bad.json"
            path.write_text(bad)
            r=cli("build","--spec",path,"--out",self.root/"out")
            self.assertEqual(r.returncode,2)
            self.assertNotIn("Traceback",r.stderr)
            self.assertFalse((self.root/"out").exists())

    def test_audit_rejects_nonfinite_csv(self):
        table=self.job/"measurements.csv"
        table.write_bytes(table.read_bytes().replace(b"635.000000",b"NaN",1))
        with self.assertRaisesRegex(ValueError,"non-finite"):
            audit(self.job)

    def test_other_instruments_have_visible_witnesses(self):
        for i,spec in enumerate([
            Spec(strings=2,frets=4,neutral=0,treble=110,bass=110),
            Spec(strings=9,treble=664,bass=621,frets=30,neutral=13,nut_spread=41,bridge_spread=64),
            Spec(strings=16,treble=1100,bass=1250,frets=36,nut_spread=71,bridge_spread=110),
        ]):
            folder=self.root/f"instrument{i}"
            with contextlib.redirect_stdout(io.StringIO()):
                generate(Board(spec),folder)
            with self.subTest(spec=spec):
                self.assertLess(audit_bench(folder)["max_error_mm"],.002)
                self.assertEqual(audit(folder)["rows"],spec.strings*(spec.frets+1))


if __name__=="__main__":
    unittest.main()
