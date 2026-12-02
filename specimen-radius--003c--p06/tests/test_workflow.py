import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from screen import read_sites, run, screening
from spatial import Site, SiteIndex

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT / "examples" / "occurrence.txt"
GAZ = ROOT / "examples" / "institutions.csv"


def table(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.out = self.directory / "results"

    def test_real_cli_and_audit(self):
        call = [sys.executable, "-B", str(ROOT/"screen.py"), str(OBS), str(GAZ), str(self.out)]
        result = subprocess.run(call, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads((self.out/"summary.json").read_text())
        self.assertEqual(summary["source_sha256"]["institutions"], hashlib.sha256(GAZ.read_bytes()).hexdigest())
        self.assertEqual(summary["status_counts"], {"flagged":3, "overlap_review":1, "clear":2, "uncertainty_review":1, "input_review":3})
        self.assertEqual(summary["review_count"], 8)
        records = table(self.out/"records.csv")
        self.assertEqual([int(r["row"]) for r in records], list(range(1,11)))
        self.assertEqual([r["datum_policy"] for r in records if not r["geodeticDatum"]], ["assumed_WGS84"]*2)
        self.assertEqual([records[i]["reason"] for i in [4,5,6]], ["invalid_uncertainty","unsupported_datum","invalid_coordinates"])
        self.assertEqual(records[0]["catalogNumber"], "0001")
        self.assertEqual(records[9]["gbifID"], "DEMO-010")
        self.assertEqual(records[8]["occurrenceID"], records[0]["occurrenceID"])
        matches = table(self.out/"matches.csv")
        self.assertEqual([r["institutionID"] for r in matches if r["row"]=="2"], ["Q26318487","Q18748726"])
        self.assertAlmostEqual(float(matches[1]["distance_m"]), 370.431, places=3)
        self.assertEqual(subprocess.run(call, capture_output=True).returncode, 2)

    def test_reconfigurable_radius_and_reference(self):
        first = run(OBS, GAZ, self.out, 0)
        second = run(OBS, GAZ, self.directory/"wider", 1000)
        self.assertGreater(second["status_counts"]["flagged"], first["status_counts"].get("flagged", 0))
        custom = self.directory/"gaz.csv"
        custom.write_text("institutionID,institutionName,decimalLatitude,decimalLongitude\nA,Field,52,-0.3\n")
        run(OBS, custom, self.directory/"local", 100)
        self.assertEqual(table(self.directory/"local"/"records.csv")[2]["nearest_id"], "A")
        self.assertEqual(table(self.directory/"local"/"records.csv")[2]["status"], "flagged")

    def test_row_provenance_for_csv_quoted_locality_bom_and_missing_id(self):
        data = self.directory/"local.csv"
        data.write_text('\ufeffoccurrenceID,decimalLongitude,decimalLatitude,locality\n001,-0.2,51,"E,\nBank"\n,50,50,other\n', encoding="utf8")
        run(data, GAZ, self.out, 100)
        a, b = table(self.out/"records.csv")
        self.assertEqual((a["row"],a["occurrenceID"],a["locality"]), ("1","001","E,\nBank"))
        self.assertEqual((b["row"],b["reason"]), ("2","missing_id"))

    def test_bad_reference_and_truncated_table_leave_no_report(self):
        bad = self.directory/"bad.csv"
        bad.write_text("institutionID,institutionName,decimalLatitude,decimalLongitude\n")
        with self.assertRaisesRegex(ValueError,"no sites"):
            run(OBS,bad,self.out,100)
        bad.write_text(bad.read_text()+"A,x,0,1\nA,y,0,2\n")
        with self.assertRaisesRegex(ValueError,"duplicate"):
            read_sites(bad)
        bad.write_text("gbifID,decimalLatitude,decimalLongitude\n1,50,0\n2,60\n")
        with self.assertRaisesRegex(ValueError,"field count"):
            run(bad,GAZ,self.out,100)
        self.assertFalse(self.out.exists())
        self.assertFalse(list(self.directory.glob(".specimen-radius-*")))

    def test_threshold_equality_and_bad_values(self):
        idx = SiteIndex([Site("site","test",0,0)])
        record = dict(gbifID="1",decimalLatitude="0",decimalLongitude="0.01",coordinateUncertaintyInMeters="5")
        d = idx.query(0,0.01,0)[0].metres
        self.assertEqual(screening(record,1,idx,d)[0]["status"],"flagged")
        self.assertEqual(screening(record,1,idx,d-5)[0]["status"],"overlap_review")
        self.assertEqual(screening(record,1,idx,d-6)[0]["status"],"clear")
        for value in ("0","-1","NaN","inf","abc"):
            record["coordinateUncertaintyInMeters"] = value
            self.assertEqual(screening(record,1,idx,d)[0]["reason"], "invalid_uncertainty")
        for value in (float("nan"), float("inf"), -1):
            with self.assertRaisesRegex(ValueError,"radius"):
                run(OBS, GAZ, self.out, value)
