"""Regression checks use literal hand-calculated expectations and exercise the CLI."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from cuecard import CardError, STANDARD, parse, q
from booth import report_page

ROOT = Path(__file__).resolve().parent
DEMO = ROOT / "examples/midnight.xml"

class TestCueCard(unittest.TestCase):
    def setUp(self):
        self.doc = ET.parse(DEMO).getroot()
        self.reels = self.doc.find(q("ReelList")).findall(q("Reel"))
        self.assets = self.reels[1].find(q("AssetList"))
        self.track = self.assets.find(q("MainMarkers"))
        self.markers = self.track.find(q("MarkerList"))
        self.picture = self.assets.find(q("MainPicture"))

    def run_card(self, start="23:59:53", legacy=False):
        return parse(ET.tostring(self.doc), start, legacy)

    def test_midnight_and_trim(self):
        card = self.run_card("2028-02-29T23:59:53")
        r = card["reels"][1]
        self.assertEqual((r["picture_duration"],r["picture_rate"],r["duration_basis"]),(240,"24","IntrinsicDuration - EntryPoint"))
        cue = r["markers"][0]
        self.assertEqual((cue["reel_seconds"],cue["picture_unit"],cue["composition_seconds"]),("2","168","12"))
        self.assertEqual(cue["wall"],{"time":"00:00:05","day":1,"date":"2028-03-01"})
        self.assertEqual(r["markers"][-1]["composition_seconds"],"479/24")
        self.assertEqual(r["markers"][-1]["wall"]["time"],"00:00:12.958")
        self.assertEqual(card["reels"][0]["markers"][0]["picture_unit"],"36")

    def test_legacy_track_origin_is_independent(self):
        ET.SubElement(self.track,q("EntryPoint")).text="6"
        ET.SubElement(self.track,q("Duration")).text="233"
        self.markers[0].find(q("Offset")).text="54"
        self.assertFalse(self.run_card()["reels"][1]["markers"])
        card = self.run_card(legacy=True)
        self.assertEqual(card["reels"][1]["markers"][0]["picture_unit"],"168")
        self.assertEqual(card["reels"][1]["markers"][0]["wall"]["time"],"00:00:05")
        self.assertIn("marker-trim-legacy",[d["code"] for d in card["diagnostics"]])
        self.assertEqual(len(card["reels"][1]["markers"]),3)

    def test_same_name_distinct_and_repeated_scope(self):
        for scope in ("urn:local:lights", STANDARD):
            c = copy.deepcopy(self.markers[0])
            c.find(q("Label")).set("scope",scope)
            self.markers.append(c)
        card=self.run_card()
        rows=[m for m in card["reels"][1]["markers"] if m["label"]=="FFEC"]
        self.assertEqual([m["scope"] for m in rows],[STANDARD,"urn:local:lights",STANDARD])
        self.assertEqual([m["ordinal"] for m in rows],[1,5,6])
        self.assertEqual(sum(d["code"]=="duplicate-label" for d in card["diagnostics"]),1)

    def test_missing_credit_and_end_boundary(self):
        self.markers[0].find(q("Label")).set("scope","urn:custom")
        self.markers[-1].find(q("Offset")).text="240"
        self.track.find(q("IntrinsicDuration")).text="240"
        card=self.run_card("")
        self.assertTrue(all(m["wall"] is None for r in card["reels"] for m in r["markers"]))
        notes={d["code"] for d in card["diagnostics"]}
        self.assertTrue({"missing-credit","marker-excluded"} <= notes)
        self.assertEqual(len(card["reels"][1]["markers"]),3)

    def test_fractional_picture_time(self):
        self.track.find(q("EditRate")).text="48 1"
        self.markers[0].find(q("Offset")).text="1"
        card=self.run_card()
        cue=card["reels"][1]["markers"][0]
        self.assertEqual((cue["picture_unit"],cue["composition_seconds"]),("241/2","481/48"))
        self.assertIn("fractional-picture",[d["code"] for d in card["diagnostics"]])

    def test_fatal_if_reel_clock_ambiguous(self):
        self.assets.append(copy.deepcopy(self.picture))
        with self.assertRaisesRegex(CardError,"Reel 2.*MainPicture"):
            self.run_card()
        self.assets.remove(self.picture)
        self.assets.find(q("MainPicture")).find(q("EditRate")).text="24 0"
        with self.assertRaisesRegex(CardError,"positive"):
            self.run_card()

    def test_escaping_namespace_and_bad_start(self):
        self.doc.find(q("ContentTitleText")).text="<script>art()</script>"
        html=report_page(self.run_card())
        self.assertIn("&lt;script&gt;art()&lt;/script&gt;",html)
        with self.assertRaises(CardError):
            self.run_card("24:00:00")
        for body in [b"<CompositionPlaylist/>", b"<!DOCTYPE xml><xml/>", b"<"]:
            with self.assertRaises(CardError):
                parse(body)

    def test_roundtrip_cli(self):
        run=subprocess.run([sys.executable,str(ROOT/"cuecard.py"),str(DEMO),"--start","23:59:53","--format","json"],check=True,capture_output=True)
        self.assertEqual(json.loads(run.stdout),self.run_card())
        bad=subprocess.run([sys.executable,str(ROOT/"cuecard.py"),str(DEMO),"--start","never"],capture_output=True)
        self.assertEqual(bad.returncode,2)
        self.assertIn(b"HH:MM:SS",bad.stderr)

if __name__=="__main__":
    unittest.main(verbosity=2)
