import unittest
from xml.etree import ElementTree as ET

import test_audit


class ReviewFindings(unittest.TestCase):
    setUp = test_audit.AuditTests.setUp
    cli = test_audit.AuditTests.cli
    report = test_audit.AuditTests.report
    write = test_audit.AuditTests.write

    def test_nested_control_cannot_match(self):
        broken = test_audit.record("DLC", "A", "Book")
        for tag in ("001", "003"):
            with self.subTest(tag=tag):
                field = broken.find(f"controlfield[@tag='{tag}']")
                ET.SubElement(field, "child").tail = "B"
                self.write(broken, test_audit.record("DLC","A","Book"))
                run = self.cli("--json", self.xml)
                self.assertEqual(run.returncode, 2)
                self.assertIn(str(self.xml), run.stderr)
                self.assertIn(f"1:1 {tag}[1]", run.stderr)
                self.assertEqual(run.stdout, "")
                field.remove(field[0])

    def test_orphans_and_missing_codes_have_field_provenance(self):
        rec = test_audit.record("DLC", "A", "Book", [
            [("a", "0306406152"), ("q", "cloth")],
            [("q", "paper"), ("q", "v. 1")]])
        field = ET.SubElement(rec, "datafield", tag="020")
        ET.SubElement(field, "subfield").text = "0152038655"
        title = rec.find("datafield[@tag='245']")
        ET.SubElement(title, "subfield", code="").text = "subtitle"
        self.write(rec)
        out = self.report()
        actual = [(i["record"], i["kind"], i["field"], i["raw"]) for i in out["issues"]]
        self.assertEqual(actual, [
            ("1:1", "missing_subfield_code", "245[1]/subfield[2]", "subtitle"),
            ("1:1", "orphan_qualifier", "020[2]$q[1]", "paper"),
            ("1:1", "orphan_qualifier", "020[2]$q[2]", "v. 1"),
            ("1:1", "missing_subfield_code", "020[3]/subfield[1]", "0152038655")])
        self.assertEqual(out["records"][0]["isbns"][0]["qualifiers"], ["cloth"])
        self.assertEqual(len(out["records"][0]["isbns"]), 1)

    def test_unsupported_encoding_never_reports_findings(self):
        self.xml.write_bytes(b'<?xml version="1.0" encoding="Shift_JIS"?>'
                             b'<record xmlns="http://www.loc.gov/MARC21/slim"/>')
        dest = self.base / "out.json"
        for opts in ([], ["--output", dest]):
            run = self.cli("--fail-on-findings", "--json", *opts, self.xml)
            self.assertEqual(run.returncode, 2)
            self.assertEqual(run.stdout, "")
            self.assertIn(str(self.xml), run.stderr)
            self.assertIn("encoding", run.stderr)
            self.assertNotIn("Traceback", run.stderr)
            self.assertFalse(dest.exists())
