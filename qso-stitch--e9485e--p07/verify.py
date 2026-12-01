"""Offline acceptance through the public CLI, in a fresh directory. Python 3.10+."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
from adi import read

ROOT = Path(__file__).resolve().parent
SAMPLES = ROOT / "samples"
SPEC = (SAMPLES / "spec-wn4azy.adi").read_bytes()


class Acceptance(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.output = self.directory / "bundle"

    def write(self, name, raw):
        path = self.directory / name
        path.write_bytes(raw if isinstance(raw, bytes) else raw.encode("ascii"))
        return path

    def run_cli(self, left, right, *args, expected=0):
        cmd = [sys.executable, "-B", str(ROOT/"stitch.py"), str(left), str(right),
               "--out", str(self.output), *args]
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=self.directory)
        self.assertEqual(result.returncode, expected, (result.stdout, result.stderr))
        self.assertNotIn("Traceback", result.stderr)
        return result

    def sample(self, *args, expected=0):
        return self.run_cli(SAMPLES/"field.adi", SAMPLES/"shack.adi", "--seconds", "15", *args, expected=expected)

    def audit(self):
        return json.loads((self.output/"audit.json").read_bytes())

    def match_golden(self, variant):
        for path in (ROOT/"evidence"/variant).iterdir():
            self.assertEqual((self.output/path.name).read_bytes(), path.read_bytes(), path.name)

    def test_default_workflow(self):
        self.sample()
        report = self.audit()
        self.assertEqual(report["summary"], dict(left=5, right=5, candidates=5, ambiguous_candidates=4,
                                             merged_pairs=1, invalid_keys=1, output=9))
        self.assertEqual(len({s for row in report["outputs"] for s in row["sources"]}), 10)
        self.assertIn("invalid UTC", report["invalid_keys"]["L5"])
        data = read(self.output/"merged.adi")
        self.assertEqual(data.records[0]["APP_FIELD_NOTE"].value, "CQ <EOR>\r\nagain")
        self.assertEqual(data.records[0]["APP_SHACK_REF"].type, "S")
        self.assertEqual(data.records[0]["RST_RCVD"].value, "579")
        self.assertEqual(data.header["USERDEF2"].value, "Rig watts")
        self.match_golden("initial")

    def test_operator_crosschecks(self):
        self.sample("--decisions", str(SAMPLES/"operator-decisions.json"))
        data = read(self.output/"merged.adi")
        self.assertEqual(len(data.records), 7)
        self.assertEqual([data.records[0][k].value for k in ("QSO_DATE", "TIME_ON", "RST_RCVD")],
                         ["20261018", "000006", "599"])
        self.assertEqual([(r["STX"].value,r["SRX"].value) for r in data.records[1:3]], [("6","31"),("7","65")])
        self.match_golden("adjudicated")

    def test_standards_sample_and_inclusive_seconds(self):
        left = SAMPLES/"spec-wn4azy.adi"
        right = self.write("near.adi", SPEC.replace(b"<time_on:4>1305", b"<time_on:6>130515"))
        self.run_cli(left, right, "--seconds", "15")
        self.assertEqual(self.audit()["summary"]["merged_pairs"],1)
        self.assertEqual(read(self.output/"merged.adi").records[0]["CALL"].value, "WN4AZY")
        self.output = self.directory/"outside"
        self.run_cli(left, right, "--seconds","14")
        self.assertEqual(self.audit()["summary"]["output"], 2)

    def test_own_calls_and_submodes(self):
        def file(name, station, sub):
            return self.write(name, SPEC.replace(b"<eor>", f"<STATION_CALLSIGN:4>{station}<SUBMODE:1>{sub}<eor>".encode("ascii")))
        left = file("a","AB1C","A")
        self.run_cli(left, file("b","CD2E","A"))
        self.assertEqual(self.audit()["summary"]["candidates"], 0)
        self.output = self.directory/"submode"
        self.run_cli(left, file("b","AB1C","B"))
        self.assertEqual(self.audit()["summary"]["candidates"], 0)

    def test_refuse_malformed_files_and_recover(self):
        for raw in (b"plain text", b"<CALL:999>X", SPEC.replace(b"<eor>", b""), b"<CALL:1>A<CALL:1>B<EOR>",
                    b"<X:1>\xff<EOR>", b"<X:no>bad<EOR>"):
            with self.subTest(raw=raw):
                result = self.run_cli(self.write("broken",raw), SAMPLES/"spec-wn4azy.adi",expected=2)
                self.assertFalse(self.output.exists())
                self.assertIn("broken",result.stderr)
        self.run_cli(self.write("broken",SPEC),SAMPLES/"spec-wn4azy.adi")
        unchanged = (self.output/"merged.adi").read_bytes()
        self.sample(expected=2)
        self.assertEqual((self.output/"merged.adi").read_bytes(),unchanged)

    def test_bad_decisions(self):
        for variant in ("stale", "duplicate", "clock halves", "two partners", "not a candidate"):
            doc = json.loads((SAMPLES/"operator-decisions.json").read_bytes())
            if variant == "stale":
                doc["inputs"]["left_sha256"] = "0"*64
            elif variant == "duplicate":
                doc["decisions"].append(doc["decisions"][0])
            elif variant == "clock halves":
                doc["decisions"][0]["take_right"] = ["TIME_ON"]
            elif variant == "two partners":
                for row in doc["decisions"]:
                    row["action"] = "merge"
            else:
                doc["decisions"][0]["left"] = "L300"
            with self.subTest(variant=variant):
                self.sample("--decisions",str(self.write("bad.json",json.dumps(doc))),expected=2)
                self.assertFalse(self.output.exists())
                self.assertEqual(list(self.directory.glob(".qso-stitch-*")), [])
        self.sample()

    def test_hold_unique_and_schema_guard(self):
        doc = json.loads((SAMPLES/"operator-decisions.json").read_bytes())
        doc["decisions"] = [dict(left="L1",right="R1",action="hold",take_right=[])]
        self.sample("--decisions",str(self.write("hold.json",json.dumps(doc))))
        self.assertEqual(self.audit()["summary"]["output"], 10)
        self.output = self.directory/"schema"
        a = self.write("a",b"A\n<USERDEF1:3:S>RIG<EOH>\n"+SPEC)
        b = self.write("b",b"B\n<USERDEF3:3:N>RIG<EOH>\n"+SPEC)
        result=self.run_cli(a,b,expected=2)
        self.assertIn("incompatible USERDEF",result.stderr)
        self.assertFalse(self.output.exists())

    def test_interval_hold_and_choice(self):
        prefix = "<CALL:4>K1AA<BAND:3>20M<MODE:2>CW<QSO_DATE:8>20261201"
        for variant, end_day in (("implicit", ""), ("explicit", "<QSO_DATE_OFF:8>20261201")):
            with self.subTest(variant=variant):
                self.output = self.directory/(variant+"-held")
                a = self.write("left",prefix+"<TIME_ON:6>100010<EOR>")
                b = self.write("right",prefix+"<TIME_ON:6>100000<TIME_OFF:6>100005"+end_day+"<EOR>")
                self.run_cli(a,b,"--seconds","10")
                self.assertEqual(self.audit()["summary"]["output"],2)
                doc=json.loads((self.output/"decisions.template.json").read_bytes())
                self.assertEqual(doc["decisions"][0]["action"],"hold")
                doc["decisions"][0]["action"]="merge"
                self.output=self.directory/(variant+"-missing-pick")
                self.run_cli(a,b,"--seconds","10","--decisions",str(self.write("pick",json.dumps(doc))),expected=2)
                for side, expected in (("left","100010"),("right","100000")):
                    self.output=self.directory/(variant+"-"+side)
                    doc["decisions"][0]["interval_source"]=side
                    self.run_cli(a,b,"--seconds","10","--decisions",str(self.write("pick",json.dumps(doc))))
                    merged=read(self.output/"merged.adi").records[0]
                    self.assertEqual(merged["TIME_ON"].value,expected)
                    self.assertEqual("TIME_OFF" in merged,side=="right")
                    self.assertEqual("QSO_DATE_OFF" in merged,side=="right" and bool(end_day))

    def test_midnight_and_contradictory_end(self):
        start="<CALL:4>K1AA<BAND:3>20M<MODE:2>CW<QSO_DATE:8>20261201<TIME_ON:6>235958"
        a=self.write("left",start+"<EOR>")
        for variant,date in (("implicit",""),("explicit","<QSO_DATE_OFF:8>20261202"),("invalid","<QSO_DATE_OFF:8>20261201")):
            self.output=self.directory/variant
            b=self.write("right",start+date+"<TIME_OFF:6>000003<EOR>")
            self.run_cli(a,b,"--seconds","0")
            if variant=="invalid":
                self.assertEqual(self.audit()["summary"]["output"],2)
                self.assertIn("precedes",self.audit()["invalid_keys"]["R1"])
            else:
                self.assertEqual(self.audit()["summary"]["output"],1)
                self.assertEqual(read(self.output/"merged.adi").records[0],read(b).records[0])

    def test_three_edge_chain(self):
        def row(t):
            return SPEC.replace(b"<time_on:4>1305",b"<TIME_ON:6>"+t)
        a=self.write("a",row(b"120000")+row(b"120020"))
        b=self.write("b",row(b"120010")+row(b"120030"))
        self.run_cli(a,b,"--seconds","10")
        self.assertEqual(self.audit()["summary"]["candidates"],3)
        self.assertEqual(self.audit()["summary"]["merged_pairs"],0)

    def test_interval_audit_and_golden_bundles(self):
        for name, args in (("interval-hold", []),
                           ("interval-checked", ["--decisions", str(SAMPLES/"interval-decisions.json")]),
                           ("interval-explicit", ["--decisions", str(SAMPLES/"interval-decisions.json"),
                                                  "--explicit-end-dates"])):
            self.output=self.directory/name
            self.run_cli(SAMPLES/"interval-left.adi", SAMPLES/"interval-right.adi", "--seconds","10",*args)
            report=self.audit()
            self.assertEqual(report["summary"]["output"],5 if name=="interval-hold" else 4)
            windows=[row["time_windows"][row["right"]] for row in report["candidates"]]
            self.assertEqual([w["duration_seconds"] for w in windows],[5,5,10,0])
            self.assertEqual(windows[1]["end_utc"],"2026-12-02T00:00:03Z")
            self.assertEqual(windows[1]["end_basis"],"inferred next UTC day")
            self.assertEqual(windows[2]["end_basis"],"explicit end date")
            if name == "interval-hold":
                self.assertEqual(report["summary"]["held_interval_candidates"],1)
            if name == "interval-explicit":
                explicit = read(self.output/"merged.adi").records
                self.assertEqual([r["QSO_DATE_OFF"].value for r in explicit],
                                 ["20261201","20261202","20261216","20261219"])
                self.assertEqual([r.get("materialized_end_date") for r in report["outputs"]],
                                 ["20261201","20261202",None,"20261219"])
            self.match_golden(name)

    def test_nested_tag_zero_and_long_length(self):
        # A literal CRLF and fake ADI tags are all payload. Records after them must survive.
        payload = b"\r\n<X:1>Z<EOR><EOH>"+b"Q"*1234
        extra = f"<APP_TEST_A:{len(payload)}:M>".encode()+payload+b"<APP_TEST_ZERO:0:S>"
        self.run_cli(self.write("a",SPEC.replace(b"<eor>",extra+b"<eor>")+SPEC),
                     self.write("b","B\n<EOH>"))
        result=read(self.output/"merged.adi")
        self.assertEqual(len(result.records),2)
        self.assertEqual(result.records[0]["APP_TEST_A"].value.encode(),payload)
        self.assertEqual(result.records[0]["APP_TEST_ZERO"].value,"")


if __name__ == "__main__":
    unittest.main(verbosity=2)
