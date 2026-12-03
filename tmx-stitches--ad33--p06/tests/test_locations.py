import csv
import io
import json
import subprocess
import sys
import unittest

from test_stitches import ROOT
from stitches import audit


class LocationTests(unittest.TestCase):
    def test_source_spelling_and_bytes(self):
        prefix = '<?xml version="1.0" encoding="ENC"?>\r\n<tmx version="1.4">\r\n<header srclang="en"/><body>\r\n'
        tu = '''  <tu tuid="tip">
    <tuv xml:lang="en"><seg><!-- <ph x="2"/> -->猫😀<ph x="1"><sub><ph x="2"/></sub></ph></seg></tuv>
    <tuv xml:lang="fr"><seg>Éléphant <ph x="1"/><ph x="2"/></seg></tuv>
  </tu></body></tmx>'''.replace('\n', '\r\n')
        for encoding in ("utf-8-sig", "utf-16"):
            with self.subTest(encoding=encoding):
                xml = prefix.replace("ENC", "utf-8" if encoding == "utf-8-sig" else "utf-16") + tu
                original = xml.encode(encoding)
                row, = audit(io.BytesIO(original), locations=True)
                points = [(row["unit_location"], '<tu tuid="tip">'),
                          (row["source_location"], '<seg>'), (row["target_location"], '<seg>')]
                finding, = row["findings"]
                points += [(finding["source_locations"][0], '<ph x="2"/>'), (finding["target_locations"][0], '<ph x="2"/>')]
                points += [(row["target_codes"][0]["location"], '<ph x="1"/>')]
                for point, spelling in points:
                    text = xml.splitlines()[point["line"]-1][point["column"]-1:]
                    self.assertTrue(text.startswith(spelling), (point, text, spelling))
                    decoder = "utf-8" if encoding == "utf-8-sig" else ("utf-16-le" if original.startswith(b"\xff\xfe") else "utf-16-be")
                    self.assertTrue(original[point["byte"]:].decode(decoder).startswith(spelling))
                self.assertEqual(finding["source_locations"][0]["line"], 5)
                self.assertNotEqual(row["source_location"], row["target_location"])

    def test_cli_csv_matches_json(self):
        fixture = ROOT / "examples/tooltip.tmx"
        args = [sys.executable, "-B", str(ROOT / "stitches.py"), str(fixture), "--locations"]
        raw = subprocess.run(args, capture_output=True, text=True, check=True)
        csvout = subprocess.run([*args, "--format","csv"], capture_output=True, text=True, check=True)
        a = [json.loads(line) for line in raw.stdout.splitlines()]
        b = list(csv.DictReader(io.StringIO(csvout.stdout)))
        self.assertEqual(len(a), 5)
        self.assertEqual(len(b), 5)
        for row, flat in zip(a,b):
            for k in ("unit_location","source_location","target_location","findings","source_codes","target_codes"):
                self.assertEqual(row[k],json.loads(flat[k]))
        data = fixture.read_bytes()
        f = a[0]["findings"][0]
        self.assertTrue(data[f["source_locations"][0]["byte"]:].startswith(b'<ph x="2">'))
        self.assertTrue(data[f["target_locations"][0]["byte"]:].startswith(b'<ph x="2">'))

    def test_missing_target_and_default_schema(self):
        doc = b'<tmx version="1.4"><header srclang="en"/><body><tu><tuv xml:lang="en"><seg/></tuv></tu></body></tmx>'
        row, = audit(io.BytesIO(doc),targets=["fr"],locations=True)
        self.assertIsNone(row["target_location"])
        self.assertEqual(doc[row["unit_location"]["byte"]:][:4],b"<tu>")
        plain, = audit(io.BytesIO(doc),targets=["fr"])
        self.assertNotIn("unit_location", plain)

    def test_single_line_bom_and_entity_spelling(self):
        xml = ("""<!DOCTYPE tmx [<!ENTITY chip '<ph x="1"/>'>]>"""
               '<tmx version="1.4"><header srclang="en"/><body><tu>'
               '<tuv xml:lang="en"><seg>&chip;</seg></tuv><tuv xml:lang="fr"><seg>&chip;</seg></tuv>'
               '</tu></body></tmx>')
        for enc in ("utf-8-sig", "utf-16"):
            with self.subTest(enc=enc):
                row, = audit(io.BytesIO(xml.encode(enc)), locations=True)
                loc = row["target_codes"][0]["location"]
                self.assertTrue(loc.get("entity_reference"))
                self.assertEqual(loc["column"] - 1, xml.rindex("&chip;"))
                self.assertEqual(row["unit_location"]["column"] - 1, xml.index("<tu>"))

    def test_chunk_split_long_start_tag(self):
        xml = ('<tmx version="1.4"><header srclang="en"/><body><tu tuid="' + 'x' * 50000 +
               '"><tuv xml:lang="en"><seg/></tuv><tuv xml:lang="fr"><seg/></tuv></tu></body></tmx>')
        row, = audit(io.BytesIO(xml.encode()), locations=True)
        self.assertEqual(row["unit_location"]["byte"], xml.index("<tu "))
        self.assertEqual(row["target_location"]["byte"], xml.rindex("<seg/>"))
