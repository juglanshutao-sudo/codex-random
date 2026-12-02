import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from barograph import parse_score, pages_for, render_page, export_file
from layout import place_measure

ROOT = Path(__file__).resolve().parents[1]
NS = {'s':'http://www.w3.org/2000/svg'}
HEAD = "title: <Rain & reeds>\nvoices: Clap | Tap\nmeter: 4/4\n"

class ScoreTest(unittest.TestCase):
    def test_source_and_length_diagnostics(self):
        with self.assertRaisesRegex(ValueError, r"line 4.*measure 1.*Tap.*3/4.*4/4"):
            parse_score(HEAD + "1 | 4 4 4")
        with self.assertRaisesRegex(ValueError, r"line 4.*'3'"):
            parse_score(HEAD + "3 | 1")

    def test_alignment_and_physical_box(self):
        score = parse_score(HEAD + "4. 8 2 | 2 4 4\n" * 12)
        pages = pages_for(score,'a4',15)
        root = ET.fromstring(render_page(score,pages,0))
        self.assertEqual(root.get('width'),'210mm')
        self.assertEqual(root.get('height'),'297mm')
        self.assertIn('<Rain & reeds>', ''.join(root.itertext()))
        for bar in root.findall('.//s:g[@class="measure"]',NS):
            columns = {}
            x, w = map(float,[bar.get('data-x'),bar.get('data-width')])
            self.assertGreaterEqual(x,15)
            self.assertLessEqual(x+w,195.001)
            for ev in bar.findall('.//s:g[@class="event"]', NS):
                tick, position = int(ev.get('data-tick')),float(ev.get('data-x'))
                self.assertGreater(position, x+1)
                self.assertLess(position, x+w-1)
                self.assertEqual(columns.setdefault(tick,position),position)

    def test_multipage_and_safe_export(self):
        score = parse_score(HEAD + "4 4 4 4 | 2 2\n"*100)
        pages = pages_for(score,'letter',15)
        self.assertGreater(len(pages.systems),1)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'edition.svg'
            out.write_text('previous')
            with self.assertRaisesRegex(ValueError, "pages"):
                export_file(score,pages,out,None)
            self.assertEqual(out.read_text(),'previous')
            export_file(score,pages,out,2)
            self.assertEqual(ET.parse(out).getroot().get('width'),'215.9mm')
            booklet = out.with_suffix('.html')
            export_file(score,pages,booklet,None)
            self.assertEqual(booklet.read_text().count('<svg '),len(pages.systems))

    def test_all_detached_measures_are_present_once(self):
        score = parse_score((ROOT/'examples/relay.rhythm').read_text())
        pages = pages_for(score,'a4',16)
        numbers = []
        for i in range(len(pages.systems)):
            root = ET.fromstring(render_page(score,pages,i))
            numbers.extend(int(g.get('data-measure')) for g in root.findall('.//s:g[@class="measure"]',NS))
        self.assertEqual(numbers,list(range(1,19)))
