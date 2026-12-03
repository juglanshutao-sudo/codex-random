import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from facets import NS, interpret


def verdict(dates, year, end=None, index=0):
    facts = interpret('000000' + dates + ' ' * 25, (year, end or year))
    return facts[index]['verdict']


class Semantics(unittest.TestCase):
    def test_loc_reference_examples(self):
        # Hand-transcribed LOC /06 examples and independently assigned verdicts.
        for dates, year, index, result in [
            ('r19831857', 1900, 0, 'miss'), ('r19831857', 1857, 1, 'hit'),
            ('r19831857', 1857, 0, 'miss'), ('r1966uuuu', 1966, 1, 'unknown'),
            ('t19821949', 1949, 1, 'hit'), ('p19821967', 1970, 0, 'miss'),
            ('q19631966', 1964, 0, 'possible'), ('i17651770', 1768, 0, 'hit'),
            ('i19881988', 1988, 0, 'hit'), ('k17961896', 1840, 0, 'hit'),
            ('m19721975', 1971, 0, 'miss'), ('e197705  ', 1977, 0, 'hit'),
            ('e197611uu', 1976, 0, 'hit'), ('d19uu1929', 1929, 0, 'hit'),
            ('d19uu1929', 1910, 0, 'possible'), ('c195u9999', 1949, 0, 'miss'),
            ('c19849999', 1984, 0, 'hit'), ('c19849999', 2040, 0, 'possible'),
            ('u1948uuuu', 1948, 0, 'hit'), ('u1948uuuu', 1949, 0, 'possible'),
            ('nuuuuuuuu', 1600, 0, 'unknown'), ('b        ', 1600, 0, 'unknown'),
            ('|||||||||', 1900, 0, 'unknown'), ('s0946    ', 946, 0, 'hit'),
        ]:
            with self.subTest(dates=dates, year=year):
                self.assertEqual(verdict(dates, year, index=index), result)

    def test_mask_holes_and_complete_window(self):
        self.assertEqual(verdict('s19u5    ', 1954), 'miss')
        self.assertEqual(verdict('s19u5    ', 1955), 'possible')
        self.assertEqual(verdict('s19u5    ', 1905, 1995), 'hit')
        self.assertEqual(verdict('q19631966', 1963, 1966), 'hit')

    def test_rejections(self):
        for dates in ['c19841990','u19481990','i19801960','d19609999','s19|5    ',
                      'e19000229','s0000    ','s9999    ','s19671968','n19901990']:
            with self.subTest(dates=dates), self.assertRaises(ValueError):
                verdict(dates, 1980)


class Workflow(unittest.TestCase):
    def invoke(self, source, out, *opts):
        return subprocess.run([sys.executable, str(ROOT / 'facets.py'), str(source),
                               '--start', '1964', '--end', '1964', '--unknown', 'exclude',
                               '--out', str(out), *opts], capture_output=True, text=True)

    def test_collection_query_and_provenance(self):
        source = ROOT / 'examples/shelf.xml'
        original = source.read_bytes()
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'reports'
            run = self.invoke(source, out)
            self.assertEqual(run.returncode, 0, run.stderr)
            rows = json.loads((out / 'results.json').read_text())
            self.assertEqual(len(rows), 23)
            for r, element in zip(rows, ET.fromstring(original), strict=True):
                self.assertEqual(r['raw008'], [x.text for x in element.findall(NS + "controlfield[@tag='008']")])
            selected = json.loads((out / 'selected.json').read_text())
            self.assertEqual({r['id'] for r in selected}, {'loc-q','loc-c','loc-u',None})
            problems = json.loads((out / 'anomalies.json').read_text())
            self.assertEqual({r['id'] for r in problems},
                             {'synthetic-backwards','synthetic-fill','synthetic-short','synthetic-duplicate',None,'synthetic-late-original'})
            with (out / 'facets.csv').open(newline='') as f:
                for row in csv.DictReader(f):
                    self.assertEqual((row['type'], row['date1'], row['date2']),
                                     (row['raw008'][6], row['raw008'][7:11], row['raw008'][11:15]))
            self.assertNotEqual(self.invoke(source, out).returncode, 0)
            self.assertEqual(source.read_bytes(), original)

    def test_role_and_inclusion_policy(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'reports'
            run = self.invoke(ROOT / 'examples/shelf.xml', out, '--role','original',
                              '--unknown','include','--possible','exclude')
            self.assertEqual(run.returncode, 0, run.stderr)
            rows = json.loads((out / 'results.json').read_text())
            results = {r['id']: r['verdict'] for r in rows}
            self.assertEqual(results['loc-r-unknown'], 'unknown')
            self.assertEqual(results['loc-q'], 'not-applicable')
            self.assertEqual(results['loc-r'], 'miss')
            self.assertEqual({r['verdict'] for r in json.loads((out/'selected.json').read_text())}, {'unknown'})

    def test_single_record_and_bad_xml(self):
        with tempfile.TemporaryDirectory() as d:
            source, out = Path(d)/'record.xml', Path(d)/'reports'
            shelf = ET.parse(ROOT/'examples/shelf.xml')
            ET.ElementTree(shelf.getroot()[0]).write(source)
            self.assertEqual(self.invoke(source, out).returncode, 0)
            for raw in ['<record/>','<','<collection xmlns="http://www.loc.gov/MARC21/slim"><bad/></collection>']:
                source.write_text(raw)
                dest = Path(d)/'rejected'
                self.assertNotEqual(self.invoke(source, dest).returncode, 0)
                self.assertFalse(dest.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
