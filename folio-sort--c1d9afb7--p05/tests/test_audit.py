import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NS = "http://www.loc.gov/MARC21/slim"

def record(agency, number, title, fields=()):
    rec = ET.Element("record")
    for tag, value in (("001", number), ("003", agency)):
        if value is not None:
            ET.SubElement(rec, "controlfield", tag=tag).text = value
    title_field = ET.SubElement(rec, "datafield", tag="245", ind1="0", ind2="0")
    ET.SubElement(title_field, "subfield", code="a").text = title
    for subfields in fields:
        field = ET.SubElement(rec, "datafield", tag="020", ind1=" ", ind2=" ")
        for code, value in subfields:
            ET.SubElement(field, "subfield", code=code).text = value
    return rec

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.xml = self.base / "records.xml"

    def write(self, *records):
        col = ET.Element("collection", xmlns=NS)
        col.extend(records)
        self.xml.write_bytes(ET.tostring(col, encoding="utf-8"))

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT/"folio.py"), *map(str, args)],
                              capture_output=True, text=True, cwd=self.base)

    def report(self, *paths):
        run = self.cli("--json", *(paths or (self.xml,)))
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def test_original_library_record(self):
        report = self.report(ROOT/"examples/sandburg.xml")
        rec = report["records"][0]
        self.assertEqual(rec["identity"], ["DLC", "92005291"])
        self.assertEqual(rec["control"]["001"][0]["raw"], "   92005291 ")
        self.assertEqual(rec["isbns"][0]["raw"], "0152038655 :")
        self.assertEqual(rec["isbns"][0]["isbn13"], "9780152038656")

    def test_matching_is_scoped_and_evidence_is_direct(self):
        a = [("a","0-306-40615-2")]
        b = [("a","0-8044-2957-X")]
        self.write(record("AAA","01","Blue", [a]), record("BBB","01","Blue", [a,b]),
                   record("AAA","01","Green",[b]), record(None,"01","Blue",[a]))
        report = self.report()
        groups = [(g["kind"], g["records"]) for g in report["groups"]]
        self.assertIn(("control_conflict", ["1:1","1:3"]), groups)
        self.assertIn(("edition_hint", ["1:1","1:2","1:4"]), groups)
        self.assertIn(("isbn_title_conflict", ["1:2","1:3"]), groups)
        self.assertEqual(len(groups), 3)
        self.assertIn("missing_003", [i["kind"] for i in report["issues"]])

    def test_normalization_and_provenance(self):
        fields = [[("a","978-0-306-40615-7 (paperback)"),("q","v. 1")],
                  [("z","0306406152")], [("a","0306406153")], [("a","9780306406157 junk")],
                  [("a","4006381333931")], [("a","9790000000001")], [("a","")]]
        self.write(record("A","1","T",fields),record("A","2","T",[[("z","0306406152")]]))
        report = self.report()
        items = report["records"][0]["isbns"]
        self.assertEqual(items[0]["qualifiers"], ["v. 1"])
        self.assertEqual(items[0]["isbn13"], "9780306406157")
        self.assertEqual(items[2]["field"], "020[3]$a[1]")
        self.assertEqual([s["status"] for s in items],
                         ["usable","canceled","bad_checksum","bad_format","bad_prefix","bad_prefix","bad_format"])
        self.assertEqual(report["groups"], [])

    def test_ambiguous_identity_single_record_and_prefix(self):
        rec = record("A","001","T",[[("a","0-8044-2957-x")]])
        ET.SubElement(rec,"controlfield",tag="003").text = "B"
        rec.set("xmlns",NS)
        self.xml.write_bytes(ET.tostring(rec))
        report = self.report()
        self.assertIsNone(report["records"][0]["identity"])
        self.assertEqual(report["issues"][0]["kind"],"repeated_003")
        self.assertEqual(report["records"][0]["isbns"][0]["isbn13"],"9780804429573")

    def test_foreign_namespace_dtd_and_incomplete_batch(self):
        for body in ['<record/>','<x xmlns="other"/>',
                     '<!DOCTYPE record><record xmlns="'+NS+'"/>',
                     '<collection xmlns="'+NS+'"><bad/></collection>', '<broken']:
            self.xml.write_text(body)
            run = self.cli("--json", ROOT/"examples/sandburg.xml", self.xml)
            self.assertEqual(run.returncode,2)
            self.assertEqual(run.stdout,"")
            self.assertNotIn("Traceback",run.stderr)

    def test_no_duplicate_inputs_and_no_overwrite(self):
        self.write(record("A","1","T"))
        orig = self.xml.read_bytes()
        self.assertEqual(self.cli(self.xml,self.xml).returncode,2)
        self.assertEqual(self.cli("--output",self.xml,self.xml).returncode,2)
        self.assertEqual(orig,self.xml.read_bytes())
        output = self.base/"report.json"
        run = self.cli("--json","--output",output,self.xml)
        self.assertEqual(run.returncode,0,run.stderr)
        self.assertEqual(json.loads(output.read_text())["summary"]["records"],1)

    def test_human_report_and_exit_policy(self):
        self.write(record("A","1","T"),record("A","1","T"))
        run = self.cli("--fail-on-findings",self.xml)
        self.assertEqual(run.returncode,1)
        self.assertIn("control_duplicate",run.stdout)
        self.assertIn("1:2",run.stdout)
        self.assertIn("records.xml",run.stdout)

if __name__ == "__main__":
    unittest.main()
