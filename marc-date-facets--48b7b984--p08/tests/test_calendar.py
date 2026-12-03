"""Calendar edge cases from the V1 review. Run at the normal CLI boundary."""
import csv
import json
from pathlib import Path
from datetime import date
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NS = '{http://www.loc.gov/MARC21/slim}'


def query(codes, lower, upper):
    with tempfile.TemporaryDirectory() as tmp:
        source, out = Path(tmp)/'calendar.xml', Path(tmp)/'report'
        root = ET.Element(NS + 'collection')
        for ident, code in codes.items():
            rec = ET.SubElement(root, NS+'record')
            ET.SubElement(rec, NS+'controlfield', tag='001').text = ident
            ET.SubElement(rec, NS+'controlfield', tag='008').text = '000000' + code + ' ' * 25
        ET.ElementTree(root).write(source, encoding='utf-8')
        subprocess.run([sys.executable, str(ROOT/'facets.py'), str(source), '--start',str(lower),
                        '--end',str(upper),'--unknown','exclude','--out',str(out)],
                       check=True, capture_output=True, text=True)
        with (out/'facets.csv').open(newline='') as stream:
            rows = {r['id']: r for r in csv.DictReader(stream)}
        return (rows, json.loads((out/'anomalies.json').read_text()),
                json.loads((out/'selected.json').read_text()))


class Calendar(unittest.TestCase):
    def test_every_year_of_twentieth_century(self):
        # Independent expected years from constructing a real Gregorian date.
        from importlib import import_module
        sys.path.insert(0, str(ROOT))
        interpret = import_module('facets').interpret
        for y in range(1900,2000):
            try:
                date(y, 2, 29)
                expected = 'possible'
            except ValueError:
                expected = 'miss'
            with self.subTest(year=y):
                self.assertEqual(interpret('000000e19uu0229' + ' '*25, (y,y))[0]['verdict'], expected)

    def test_review_reproduction(self):
        codes = {'partial':'e19uu0229', 'bad':'e19000229', 'good':'e20000229',
                 'month':'e197102  ', 'unknown-day':'e197102uu', 'unknown-year':'euuuu0229'}
        for year, expected in [(1900,'miss'),(1904,'possible'),(1971,'miss'),(1972,'possible')]:
            rows, anomalies, selected = query(codes, year, year)
            with self.subTest(year=year):
                self.assertEqual(rows['partial']['verdict'], expected)
                self.assertEqual(rows['unknown-year']['verdict'], expected)
                self.assertEqual((int(rows['partial']['start_min']), int(rows['partial']['start_max'])), (1904,1996))
                self.assertEqual({r['id'] for r in anomalies}, {'bad'})
                self.assertEqual('partial' in {r['id'] for r in selected}, expected == 'possible')
                if year == 1971:
                    self.assertEqual([rows[k]['verdict'] for k in ('month','unknown-day')], ['hit','hit'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
