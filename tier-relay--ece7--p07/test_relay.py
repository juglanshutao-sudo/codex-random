import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from tier_relay import export_rows, write_rows

HERE = Path(__file__).resolve().parent
GOOD = HERE / "examples/harbor.eaf"
BROKEN = HERE / "examples/interrupted.eaf"


class RelayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "corpus.eaf"

    def altered(self, before, after):
        xml = GOOD.read_text(encoding="utf-8")
        self.assertIn(before, xml)
        self.path.write_text(xml.replace(before, after, 1), encoding="utf-8")
        return self.path

    def row(self, aid):
        return next(row for row in export_rows(self.path) if row["id"] == aid)

    def cli(self, *args):
        return subprocess.run([sys.executable, str(HERE / "tier_relay.py"), *args],
                              capture_output=True, encoding="utf-8")

    def test_chain_and_predecessor_in_distinct_orders(self):
        rows = export_rows(GOOD, sort="time")
        self.assertEqual([r["id"] for r in rows], ["u1","w1","w2","g1","g2"])
        self.assertEqual([r["source_row"] for r in rows], [1,3,2,4,5])
        self.assertEqual(rows[-1]["chain"], ["g2","w2","u1"])
        self.assertEqual((rows[-1]["begin"],rows[-1]["end"]), (1250,3120))
        self.assertEqual([r["sibling_rank"] for r in rows], [None,1,2,1,1])
        self.assertEqual(export_rows(GOOD, ["词义"])[0]["root_tier"], "话语")

    def test_incomplete_link_and_order(self):
        rows = {r["id"]:r for r in export_rows(BROKEN)}
        self.assertEqual([rows["r1"][key] for key in ("begin","end","timing")],
                         [0,None,"unresolved"])
        self.assertIn("end_time_unassigned", rows["r1"]["issues"])
        self.assertIn("multiple_order_heads", rows["r1"]["issues"])
        self.assertIsNone(rows["r2"]["sibling_rank"])
        self.assertEqual(rows["r3"]["chain"], ["r3","lost"])
        self.assertIsNone(rows["r3"]["root_id"])

    def test_reference_cycle(self):
        self.altered('ANNOTATION_ID="w2" ANNOTATION_REF="u1"',
                     'ANNOTATION_ID="w2" ANNOTATION_REF="g2"')
        row = self.row("g2")
        self.assertEqual(row["chain"], ["g2", "w2", "g2"])
        self.assertIn("reference_cycle",row["issues"])
        self.assertIsNone(row["begin"])

    def test_predecessor_cycle(self):
        self.altered('ANNOTATION_ID="w1"', 'ANNOTATION_ID="w1" PREVIOUS_ANNOTATION="w2"')
        row = self.row("w1")
        self.assertEqual(row["issues"], ["previous_cycle"])
        self.assertIsNone(row["sibling_rank"])
        self.assertEqual(row["timing"], "inherited")

    def test_predecessor_outside_group(self):
        self.altered('PREVIOUS_ANNOTATION="w1"', 'PREVIOUS_ANNOTATION="g1"')
        self.assertIn("previous_outside_group", self.row("w2")["issues"])

    def test_tier_mismatch_propagates(self):
        self.altered('PARENT_REF="话语"', 'PARENT_REF="错误"')
        self.assertEqual(self.row("g2")["issues"], ["parent_tier_mismatch"])

    def test_slot_diagnostics(self):
        for attr, value, issue in [
                ('TIME_SLOT_REF1="ts1"', 'TIME_SLOT_REF1="absent"', "begin_slot_missing"),
                ('TIME_VALUE="1250"', 'TIME_VALUE="-1"', "begin_time_invalid"),
                ('TIME_VALUE="1250"', 'TIME_VALUE="4294967296"', "begin_time_invalid"),
                ('TIME_VALUE="1250"', 'TIME_VALUE="4000"', "reversed_interval")]:
            with self.subTest(issue=issue):
                self.altered(attr,value)
                row = self.row("g2")
                self.assertEqual(row["timing"], "unresolved")
                self.assertEqual(row["issues"], [issue])

    def test_aligned_child_tier_stops_at_own_slot(self):
        self.altered('TIER_ID="话语" LINGUISTIC_TYPE_REF', 'TIER_ID="话语" PARENT_REF="上层" LINGUISTIC_TYPE_REF')
        self.assertEqual(self.row("g1")["root_id"], "u1")

    def test_frame_unit_is_native(self):
        self.altered('TIME_UNITS="milliseconds"','TIME_UNITS="PAL-frames"')
        self.assertEqual((self.row("w1")["unit"],self.row("w1")["end"]), ("PAL-frames",3120))

    def test_tsv_multiline_unicode(self):
        self.altered("recede&#9;PFV", '“潮”&#9;line&#10;&quot;two&quot;')
        rows = export_rows(self.path)
        stream = io.StringIO(newline="")
        write_rows(stream, rows,"tsv")
        values = list(csv.DictReader(io.StringIO(stream.getvalue(), newline=""), dialect="excel-tab"))
        self.assertEqual(values[-1]["value"], '“潮”\tline\n"two"')
        self.assertEqual(json.loads(values[-1]["chain"]), ["g2","w2","u1"])

    def test_quality_gate_and_error_atomicity(self):
        dest = Path(self.tmp.name) / "out.json"
        result = self.cli(BROKEN,"--strict","--format","json","-o",dest)
        self.assertEqual(result.returncode,1)
        self.assertEqual(len(json.loads(dest.read_text())),4)
        before = dest.read_bytes()
        for bad in ['<not-xml', '<x/>', GOOD.read_text().replace('ANNOTATION_ID="w1"','ANNOTATION_ID="w2"')]:
            self.path.write_text(bad)
            self.assertEqual(self.cli(self.path,"-o",dest).returncode,2)
            self.assertEqual(dest.read_bytes(),before)
        self.assertEqual(self.cli(GOOD,"--tier","absent","-o",dest).returncode,2)
        self.assertEqual(dest.read_bytes(),before)
        self.path.write_bytes(GOOD.read_bytes())
        self.assertEqual(self.cli(self.path,"-o",self.path).returncode,2)
        self.assertEqual(self.path.read_bytes(),GOOD.read_bytes())

    def test_empty_tier(self):
        doc = ET.parse(GOOD)
        ET.SubElement(doc.getroot(),"TIER",TIER_ID="empty",LINGUISTIC_TYPE_REF="utterance")
        doc.write(self.path, encoding="utf-8")
        self.assertEqual(export_rows(self.path,["empty"]),[])


if __name__ == "__main__":
    unittest.main()
