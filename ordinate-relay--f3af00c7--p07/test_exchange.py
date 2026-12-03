import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from ordinate_relay import BundleMismatch, decode, save, verify_bundle

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT/"examples/difdup.jdx"


class ExchangeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)/"delivery"
        raw = SOURCE.read_bytes()
        self.spectrum = decode(raw.decode())
        self.spectrum.report["input_sha256"] = hashlib.sha256(raw).hexdigest()
        save(self.spectrum,self.folder)
        self.checks = self.folder/"checks.json"
        self.csv = self.folder/"spectrum.csv"

    def verify(self):
        return verify_bundle(self.spectrum,self.folder)

    def expect_problem(self, code, location):
        with self.assertRaises(BundleMismatch) as ctx:
            self.verify()
        self.assertEqual((ctx.exception.code,ctx.exception.location),(code,location))

    def test_csv_cell_identity(self):
        with self.csv.open(newline="") as f:
            original = list(csv.reader(f))
        for index, column, value, field in [(0,1,"x [nm]",""),(1,4,"17","source_line"),
            (2,1,"3997","x [1/CM]"),(5,2,"0.11","y [ABSORBANCE]"),(10,3,"0","raw_y"),(11,0,"8","point")]:
            with self.subTest(index=index,column=column):
                edited = [row.copy() for row in original]
                edited[index][column] = value
                with self.csv.open("w",newline="") as f:
                    csv.writer(f).writerows(edited)
                self.expect_problem("CSV_VALUE" if index else "CSV_HEADER",
                                    f"spectrum.csv:{index+1}" + (f":{field}" if index else ""))

    def test_missing_extra_and_unreadable_artifacts(self):
        lines = self.csv.read_text().splitlines()
        for changed, code, location in [(lines[:-1],"CSV_COUNT","spectrum.csv:13"),
                                       (lines+[lines[-1]],"CSV_COUNT","spectrum.csv:14"),
                                       ([lines[0],"1,2,3"],"CSV_COLUMNS","spectrum.csv:2")]:
            self.csv.write_text("\n".join(changed)+"\n")
            self.expect_problem(code,location)
        self.csv.unlink()
        self.expect_problem("CSV_READ","spectrum.csv:1")
        self.checks.write_text('{"points":12,"points":4}')
        self.expect_problem("REPORT_READ","checks.json")

    def test_report_provenance_and_old_receipts(self):
        original = self.checks.read_text()
        for path, val, code, location in [
            (["input_sha256"],"0"*64,"SOURCE_DIGEST","checks.json.input_sha256"),
            (["factor_sources","YFACTOR","line"],8,"REPORT_CONTENT","checks.json.factor_sources.YFACTOR.line"),
            (["records",1,"raw_y_check"],"5","REPORT_CONTENT","checks.json.records[1].raw_y_check"),
            (["records",1,"tokens","DIF"],True,"REPORT_CONTENT","checks.json.records[1].tokens.DIF"),
            (["y_unit"],"K","REPORT_CONTENT","checks.json.y_unit")]:
            with self.subTest(path=path):
                report = json.loads(original)
                obj = report
                for k in path[:-1]:
                    obj = obj[k]
                obj[path[-1]] = val
                self.checks.write_text(json.dumps(report))
                self.expect_problem(code,location)
        report = json.loads(original)
        del report["bundle_schema"]
        self.checks.write_text(json.dumps(report))
        self.expect_problem("REPORT_SCHEMA","checks.json.bundle_schema")
        self.assertEqual(verify_bundle(self.spectrum,self.folder,True)["receipt_version"],"V2")
        del report["factor_sources"]
        self.checks.write_text(json.dumps(report))
        self.assertEqual(verify_bundle(self.spectrum,self.folder,True)["receipt_version"],"V1")

    def test_cli_distinguishes_source_error_from_export_change(self):
        args = [sys.executable,str(ROOT/"ordinate_relay.py")]
        def run(source):
            return subprocess.run(args+[str(source),"--verify",str(self.folder)],capture_output=True,text=True)
        ok = run(SOURCE)
        self.assertEqual(ok.returncode,0,ok.stderr)
        self.assertEqual(json.loads(ok.stdout)["verified_y_checks"],3)
        wrong = run(ROOT/"examples/affn.jdx")
        self.assertEqual((wrong.returncode,json.loads(wrong.stderr)["code"]),(3,"SOURCE_DIGEST"))
        bad = run(ROOT/"examples/bad-relay.jdx")
        self.assertEqual((bad.returncode,json.loads(bad.stderr)["code"]),(2,"Y_CHECK"))
        self.csv.write_text(self.csv.read_text().replace("-0.05","-0.06",1))
        modified = run(SOURCE)
        self.assertEqual((modified.returncode,json.loads(modified.stderr)["code"]),(3,"CSV_VALUE"))
