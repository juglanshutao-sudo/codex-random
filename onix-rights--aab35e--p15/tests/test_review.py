import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from model import audit_xml, link_references
from rights import DATA_BEGIN, DATA_END, csv_text, html_text


PROJECT = Path(__file__).resolve().parents[1]


def declaration(code, countries="CA"):
    return (f"<SalesRights><SalesRightsType>{code}</SalesRightsType>"
            f"<Territory><CountriesIncluded>{countries}</CountriesIncluded></Territory></SalesRights>")


def one(content, country="CA", extra=""):
    xml = (f'<ONIXMessage release="3.1"><Product><RecordReference>sample</RecordReference>'
           f'<PublishingDetail>{content}</PublishingDetail>{extra}</Product></ONIXMessage>')
    return audit_xml(xml, [country], "test.xml")[0]


def embedded(html):
    return json.loads(html.split(DATA_BEGIN)[1].split(DATA_END)[0])


class RightsClassification(unittest.TestCase):
    def test_not_for_sale_codes(self):
        for code in ("03", "04", "05", "06"):
            with self.subTest(code=code):
                row = one(declaration(code))
                self.assertEqual(row["status"], "not_for_sale")
                self.assertEqual(row["statements"][0]["raw_type"], code)

    def test_repeated_compatible_and_incompatible_not_for_sale(self):
        for left, right, result in [("01", "01", "overlap"), ("03", "04", "overlap"),
                                    ("04", "05", "conflict"), ("01", "06", "conflict")]:
            for pair in [(left, right), (right, left)]:
                row = one("".join(declaration(code) for code in pair))
                self.assertEqual(row["status"], result)
                self.assertEqual([s["raw_type"] for s in row["statements"]], list(pair))

    def test_unknown_type_and_restrictions(self):
        for code in ("00", "07", "08", "99", ""):
            self.assertEqual(one(declaration(code))["status"], "review")
        restriction = "<SalesRestriction><SalesRestrictionType>04</SalesRestrictionType></SalesRestriction>"
        local = declaration("02").replace("</Territory>", "</Territory>" + restriction)
        self.assertTrue(one(local)["statements"][0]["restrictions"])
        self.assertEqual(one(local)["status"], "review")
        global_row = one(declaration("02") + restriction)
        self.assertEqual(global_row["status"], "review")
        self.assertIn("PublishingDetail/SalesRestriction[1]", global_row["restrictions"][0])

    def test_neither_supply_nor_other_products_leak_into_rights(self):
        foreign = f"<ProductSupply><Market>{declaration('01')}</Market></ProductSupply>"
        self.assertEqual(one("", extra=foreign)["status"], "missing")
        xml = ('<ONIXMessage release="3.0"><Product><RecordReference>A</RecordReference>'
               f'<PublishingDetail>{declaration("03")}</PublishingDetail></Product>'
               '<Product><RecordReference>B</RecordReference></Product></ONIXMessage>')
        rows = audit_xml(xml, ["CA", "DE"], "two.xml")
        self.assertEqual([(r["record_reference"], r["status"]) for r in rows],
                         [("A", "not_for_sale"), ("A", "missing"), ("B", "missing"), ("B", "missing")])

    def test_possible_region_prevents_fallback(self):
        row = one(declaration("01").replace("CountriesIncluded>CA</CountriesIncluded",
                                            "RegionsIncluded>NAFTA</RegionsIncluded")
                  + "<ROWSalesRightsType>02</ROWSalesRightsType>")
        self.assertEqual(row["status"], "review")
        self.assertEqual([t["scope"] for t in row["statements"]], ["uncertain", "unused"])

    def test_row_00_and_malformed_fallback(self):
        valid = declaration("01", "DE")
        row = "<ROWSalesRightsType>00</ROWSalesRightsType>"
        self.assertEqual(one(valid + row)["status"], "missing")
        for body in [row, row + valid, valid + row + row]:
            self.assertEqual(one(body)["status"], "review")
        self.assertEqual(one(valid + row.replace("00", "99"))["status"], "review")

    def test_namespace_and_release(self):
        for xml in ['<ONIXmessage release="3.0"><product/></ONIXmessage>',
                    '<ONIXMessage release="2.1"><Product/></ONIXMessage>',
                    '<ONIXMessage xmlns="urn:wrong" release="3.0"><Product/></ONIXMessage>']:
            with self.assertRaises(ValueError):
                audit_xml(xml, ["US"], "bad.xml")


class Reports(unittest.TestCase):
    def test_openable_demo_has_real_evidence(self):
        actual = []
        for file in ["examples/03-conflict.xml", "examples/mixed/atlantic.xml", "examples/mixed/pacific.xml"]:
            actual.extend(audit_xml((PROJECT / file).read_bytes(), ["CA", "NZ"], file))
        link_references(actual)
        self.assertEqual(embedded((PROJECT / "report.html").read_text(encoding="utf-8")), actual)

    def test_safe_html_and_csv_keep_record_identity(self):
        row = one(declaration("01"))
        row["record_reference"] = '=<tag>, "</script>&"'
        self.assertEqual(embedded(html_text([row]))[0], row)
        self.assertNotIn(row["record_reference"], html_text([row]))
        sheet = list(csv.DictReader(io.StringIO(csv_text([row]))))
        self.assertEqual(sheet[0]["RecordReference"], "'" + row["record_reference"])
        self.assertIn("SalesRights[1]", sheet[0]["evidence"])

    def test_cli_and_failed_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "reports"
            command = [sys.executable, str(PROJECT / "rights.py")]
            demo = subprocess.run(command + ["demo", "--countries", "CA,US", "--out", str(out)],
                                  cwd=tmp, capture_output=True, text=True)
            self.assertEqual(demo.returncode, 0, demo.stderr)
            rows = json.loads((out / "audit.json").read_text(encoding="utf-8"))
            self.assertEqual(len(rows), 2 * len(list((PROJECT / "examples").glob("*.xml"))))
            self.assertEqual(embedded((out / "review.html").read_text(encoding="utf-8")), rows)
            with (out / "markets.csv").open(newline="", encoding="utf-8") as report:
                self.assertEqual(len(list(csv.DictReader(report))), len(rows))
            bad = Path(tmp) / "bad.xml"
            bad.write_text("<broken", encoding="utf-8")
            before = (out / "audit.json").read_bytes()
            sample = PROJECT / "examples" / "03-conflict.xml"
            failed = subprocess.run(command + ["audit", str(sample), str(bad), "--countries", "CA",
                                               "--out", str(out)], cwd=tmp, capture_output=True, text=True)
            self.assertEqual(failed.returncode, 2)
            self.assertIn("bad.xml", failed.stderr)
            self.assertEqual((out / "audit.json").read_bytes(), before)
