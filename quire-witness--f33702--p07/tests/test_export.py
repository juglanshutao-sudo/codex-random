import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NS = {"s":"http://www.w3.org/2000/svg"}


def run(*args):
    return subprocess.run([sys.executable,"-B","quire.py",*map(str,args)], cwd=ROOT,
                          capture_output=True, text=True)


class ExportTests(unittest.TestCase):
    def test_paper_and_spreads_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "packet"
            cmd = run("export","examples/cabinet.json",out)
            self.assertEqual(cmd.returncode,0,cmd.stderr)
            with (out / "sheets.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual((rows[1]["outer_left"],rows[1]["outer_right"]),("5.original.v","2.r"))
            self.assertEqual(rows[2]["certainty"],"proposed")
            diagram = ET.parse(out / "q001-01.svg").getroot()
            self.assertEqual((diagram.get("width"),diagram.get("height")),("210mm","297mm"))
            self.assertEqual({(p.get("data-from"),p.get("data-to")) for p in diagram.findall(".//s:path[@data-from]",NS)},
                             {("1","6"),("2","5.original"),("3","4")})
            self.assertEqual(len(diagram.findall(".//s:g[@data-material]",NS)),8)
            self.assertNotEqual(run("export","examples/cabinet.json",out).returncode,0)
            self.assertEqual(len(list(out.glob("*.svg"))),1)

    def test_locate_replacement_and_original(self):
        result = run("locate","examples/cabinet.json","--folio","22b")
        self.assertEqual(result.returncode,0,result.stderr)
        hit = json.loads(result.stdout)["hits"][0]
        self.assertEqual(hit["material"]["form"],"singleton")
        self.assertEqual(hit["relations"],[])
        result = run("locate","examples/cabinet.json","--quire","A","--material","5.original")
        self.assertEqual(json.loads(result.stdout)["hits"][0]["relations"][0]["mate"],"2")
        self.assertEqual(run("locate","examples/cabinet.json","--folio","999").returncode,1)

    def test_wide_labels_are_bounded_and_full_values_survive_export(self):
        data = json.loads((ROOT / "examples/cabinet.json").read_text())
        data["object"] = "MS " + "M" * 43
        data["quires"][0]["leaves"][0]["folio"] = "W" * 12
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "wide.json"
            source.write_text(json.dumps(data))
            out = Path(tmp) / "packet"
            self.assertEqual(run("export", source, out).returncode, 0)
            svg = ET.parse(out / "q001-01.svg")
            labels = [e.text for e in svg.findall(".//s:text", NS)]
            self.assertNotIn(data["object"], labels)
            self.assertNotIn("W"*12, labels)
            self.assertIn("W"*12, (out / "materials.csv").read_text())
            self.assertEqual(json.loads((out / "input.json").read_text()), data)

    def test_bad_input_leaves_no_packet(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.json"
            p.write_text('{"version":1,"version":1}')
            out = Path(tmp) / "report"
            r = run("export",p,out)
            self.assertEqual(r.returncode,2)
            self.assertIn("repeated JSON",r.stderr)
            self.assertFalse(out.exists())

