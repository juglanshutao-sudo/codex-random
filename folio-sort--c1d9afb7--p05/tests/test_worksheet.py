import json
import shutil
import unittest
from xml.etree import ElementTree as ET

import test_audit


class WorksheetTests(unittest.TestCase):
    setUp = test_audit.AuditTests.setUp
    cli = test_audit.AuditTests.cli
    write = test_audit.AuditTests.write

    def sheet(self, *files):
        run = self.cli("--worksheet", *files)
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def initialize(self):
        self.loc = self.base / "loc.xml"
        shutil.copyfile(test_audit.ROOT / "examples/sandburg.xml", self.loc)
        self.vendor = test_audit.record("V", "A7", "Arithmetic.", [[("a","9780152038656")]])
        self.write(self.vendor)
        sheet = self.sheet(self.xml, self.loc)
        self.assertEqual(len(sheet["cases"]), 1)
        case = sheet["cases"][0]
        self.assertEqual(case["key"], "9780152038656")
        self.assertEqual(case["members"][1]["edition"], ["1st ed."])
        self.assertEqual(case["members"][0]["evidence"][0]["raw"], "9780152038656")
        self.assertEqual(len(case["fingerprint"]), 64)
        self.previous = self.base / "decisions.json"
        case.update(decision="dismissed", note="Reviewed physical copies.")
        self.previous.write_text(json.dumps(sheet))
        return sheet

    def apply(self):
        run = self.cli("--decisions", self.previous, "--json", self.loc, self.xml)
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def test_decision_survives_input_and_record_reordering(self):
        self.initialize()
        self.write(test_audit.record("V", "Z", "Unrelated"), self.vendor)
        group = self.apply()["groups"][0]
        self.assertEqual(group["review"]["status"], "dismissed")
        self.assertEqual(group["review"]["note"], "Reviewed physical copies.")
        self.assertEqual(group["records"], ["1:1", "2:2"])

    def test_changed_metadata_or_members_reopen_case(self):
        self.initialize()
        extra = ET.SubElement(self.vendor, "datafield", tag="500")
        ET.SubElement(extra, "subfield", code="a").text = "Newly received statement."
        self.write(self.vendor)
        review = self.apply()["groups"][0]["review"]
        self.assertEqual(review["status"], "changed")
        self.assertEqual(review["prior_decision"], "dismissed")
        self.assertEqual(review["prior_note"], "Reviewed physical copies.")
        follow = self.sheet("--decisions", self.previous, self.loc, self.xml)
        self.assertEqual(follow["cases"][0]["decision"], "pending")
        self.vendor.remove(extra)
        self.write(self.vendor, self.vendor)
        isbn_case, = [g for g in self.apply()["groups"] if g["kind"] == "edition_hint"]
        self.assertEqual(isbn_case["review"]["status"], "changed")

    def test_removed_cases_and_new_keys_remain_visible(self):
        sheet = self.initialize()
        original = (self.xml.read_bytes(), self.loc.read_bytes(), self.previous.read_bytes())
        first = self.cli("--decisions", self.previous, self.loc, self.xml)
        self.assertIn("dismissed", first.stdout)
        self.assertEqual(original, (self.xml.read_bytes(), self.loc.read_bytes(), self.previous.read_bytes()))
        self.write(test_audit.record("V", "1","X"),test_audit.record("V", "1","Y"))
        result = self.apply()
        self.assertEqual(result["groups"][0]["review"]["status"], "pending")
        self.assertEqual(result["retired_cases"][0]["key"], sheet["cases"][0]["key"])
        self.assertEqual(result["retired_cases"][0]["decision"], "dismissed")

    def test_malformed_and_duplicate_decisions_do_not_write_report(self):
        sheet = self.initialize()
        case = sheet["cases"][0]
        out = self.base / "out.json"
        for content in (None, {}, {"schema":"wrong","cases":[]},
                        dict(sheet,cases=[case,case]),dict(sheet,cases=[dict(case,decision=[])]),
                        dict(sheet,cases=[dict(case,fingerprint="short")])):
            self.previous.write_text(json.dumps(content))
            run = self.cli("--decisions",self.previous,"--output",out,self.loc,self.xml)
            self.assertEqual(run.returncode,2)
            self.assertIn(str(self.previous),run.stderr)
            self.assertNotIn("Traceback",run.stderr)
            self.assertFalse(out.exists())


    def test_edition_field_is_audited_when_presented(self):
        self.initialize()
        extra = ET.SubElement(self.vendor, "datafield", tag="250")
        sub = ET.SubElement(extra, "subfield", code="a")
        sub.text = "2nd"
        ET.SubElement(sub, "child").tail = "ed."
        self.write(self.vendor)
        run = self.cli("--worksheet", self.xml, self.loc)
        self.assertEqual(run.returncode, 2)
        self.assertIn("250[1]", run.stderr)
        self.assertEqual(run.stdout, "")
