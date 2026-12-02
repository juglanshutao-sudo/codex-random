import csv
from itertools import product
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as X

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples/workbook.pef"
NS = "{http://www.daisy.org/ns/2008/pef}"


def signatures(path):
    """Independent reader records resolved layout, individual rows and row gaps."""
    result = []
    for v in X.parse(path).findall(f"{NS}body/{NS}volume"):
        for s in v.findall(NS+"section"):
            a = v.attrib | s.attrib
            for p in s.findall(NS+"page"):
                gap = p.get("rowgap", a["rowgap"])
                result.append(((int(a["cols"]), int(a["rows"]), a["duplex"] in ("true","1")),
                               [(r.text or "", int(r.get("rowgap", gap))) for r in p]))
    return result


class Jobs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.source = self.base/"source.pef"
        self.source.write_bytes(SAMPLE.read_bytes())
        self.out = self.base/"result"

    def cli(self, mode="pack", *args):
        if not args:
            args = ("--sheets-per-volume", "3")
        return subprocess.run([sys.executable, str(ROOT/"embossfold.py"), mode, str(self.source),
                               "--out", str(self.out), *args], capture_output=True, text=True)

    def trace(self):
        with (self.out/"sheets.csv").open(newline="") as f:
            return list(csv.DictReader(f))

    def test_pack_reflows_volume_boundary_and_preserves_every_row_and_gap(self):
        result = self.cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(signatures(self.source), signatures(self.out/"book.pef"))
        rows = self.trace()
        self.assertEqual([(r["volume"], r["recto_page"], r["verso_page"]) for r in rows],
                         [("1","1","2"),("1","3",""),("2","4",""),("2","5",""),("2","6","7")])
        self.assertEqual(rows[-1]["source_volume"], "2")
        self.assertEqual(rows[-1]["source_sheet"], "1")
        self.assertEqual(rows[1]["verso_state"], "duplex-section-end")
        self.assertEqual(rows[3]["verso_state"], "simplex")

    def test_replace_unordered_overlapping_requests_with_empty_page(self):
        res = self.cli("replace","--sheet","2:1","--sheet","1:4","--sheet","1:2","--sheet","1:4")
        self.assertEqual(res.returncode, 0, res.stderr)
        pages = signatures(self.source)
        self.assertEqual(signatures(self.out/"book.pef"), [pages[i-1] for i in (3,5,6,7)])
        self.assertEqual([r["verso_page"] for r in self.trace()], ["","","7"])

    def test_replacement_selects_single_or_disjoint_full_sheets(self):
        t = self.source.read_text().replace("<page><row>⠉</row></page>",
              "<page><row>⠉</row></page>" * 4)
        self.source.write_text(t)
        res = self.cli("replace", "--sheet", "1:1", "--sheet", "1:3")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual([(r["recto_page"],r["verso_page"]) for r in self.trace()], [("1","2"),("5","6")])
        self.assertEqual(len(list(X.parse(self.out/"book.pef").iter(NS+"section"))), 1)

    def test_changes_of_effective_geometry_open_a_new_volume(self):
        self.source.write_text(self.source.read_text().replace('duplex="false" rowgap="2"',
                                                                'duplex="false" rowgap="2" cols="7"'))
        self.assertEqual(self.cli("pack", "--sheets-per-volume","100").returncode, 0)
        self.assertEqual([r["volume"] for r in self.trace()], ["1","1","2","2","3"])

    def test_schema_number_lexemes_and_utf16(self):
        text = self.source.read_text().replace('UTF-8','UTF-16').replace('="true"','="1"').replace('="false"','="0"').replace('rows="6"','rows=" +006 "')
        self.source.write_bytes(text.encode("utf-16"))
        self.assertEqual(self.cli().returncode, 0)
        self.assertEqual(self.trace()[0]["rows"], "6")

    def test_invalid_inputs_fail_without_output(self):
        raw = self.source.read_text()
        for old, new, error in [
                ('rows="6"', 'rows="0"', '@rows'),
                ('cols="8"', 'cols="2"', 'cells exceed'),
                ('⠁⠃⠀','⠁⠃ ', 'non-braille'),
                ('<row/>','<row rowgap="20"/>','quarter-rows'),
                ('<page><row>⠉','<page cols="1"><row>⠉','unsupported attribute'),
                ('<row>⠙</row>','<extra xmlns="urn:x"><row>⠙</row></extra>','unsupported child'),
                ('<section>', '<section duplex="yes">','@duplex'),
                ('<body>', '<body>stray text','unexpected text'),
                ('<pef xmlns', '<!DOCTYPE pef><pef xmlns','DOCTYPE'),
                ('<dc:format>', '<dc:format>x','dc:format'),
                ('<section>', '<section/><section>', 'at least one page'),
                ('<body>', '<body><oops/>','unsupported child')]:
            with self.subTest(error=error):
                self.source.write_text(raw.replace(old,new))
                res = self.cli()
                self.assertEqual(res.returncode, 2)
                self.assertIn(error, res.stderr)
                self.assertFalse(self.out.exists())

    def test_budget_and_hardware_errors_identify_source(self):
        for args, phrase in [(("--sheets-per-volume","1"),"v1/s1: intact section needs 2"),
                             (("--sheets-per-volume","5","--max-rows","5"),"v1/s1: 8 columns")]:
            with self.subTest(args=args):
                res = self.cli("pack", *args)
                self.assertEqual(res.returncode, 2)
                self.assertIn(phrase, res.stderr)
                self.assertFalse(self.out.exists())

    def test_command_and_range_errors(self):
        for s in ["0:1","1:1-5","1:2-1","3:1","1:999999999999999-99999999999999999999999","oops"]:
            res = self.cli("replace","--sheet",s)
            self.assertEqual(res.returncode, 2)
            self.assertFalse(self.out.exists())

    def test_refuses_existing_job(self):
        self.out.mkdir()
        sentinel = self.out/"sheets.csv"
        sentinel.write_text("still here")
        res = self.cli()
        self.assertEqual(res.returncode, 2)
        self.assertEqual(sentinel.read_text(),"still here")

    def test_preserves_foreign_header_and_page_attributes(self):
        text = self.source.read_text().replace("<dc:title>", '<x:hint xmlns:x="urn:lab">card</x:hint><dc:title>').replace("<page/>", '<page xml:lang="nl"/>')
        self.source.write_text(text)
        self.assertEqual(self.cli().returncode, 0)
        out = X.parse(self.out/"book.pef")
        self.assertEqual(out.find(".//{urn:lab}hint").text,"card")
        self.assertTrue(any(p.get("{http://www.w3.org/XML/1998/namespace}lang")=="nl" for p in out.iter(NS+"page")))


class PackingOracle(unittest.TestCase):
    def test_ordered_greedy_against_exhaustive_boundaries(self):
        from embossfold import pack, Section, Layout
        # Enumerate four whole sections of 1–3 sheets at two paper dimensions.
        # Each of the eight possible cut sets is evaluated independently.
        layouts = [Layout(30,20,0,True), Layout(32,20,0,True)]
        for lengths in product(range(1,4), repeat=4):
            for shapes in product(range(2), repeat=4):
                sections=[Section(1,i+1,None,layouts[sh],(None,)*n)
                          for i,(n,sh) in enumerate(zip(lengths,shapes))]
                for budget in range(max(lengths), 6):
                    best = 4
                    for mask in range(8):
                        ends = [i+1 for i in range(3) if mask & (1<<i)] + [4]
                        begins = [0] + ends[:-1]
                        if all(sum(lengths[a:b])<=budget and len(set(shapes[a:b]))==1
                               for a,b in zip(begins,ends)):
                            best = min(best,len(ends))
                    self.assertEqual(len(pack(sections,budget)),best)
