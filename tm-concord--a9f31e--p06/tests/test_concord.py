import csv
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from matching import Matcher
from memory import visible

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / 'examples/workshop.tmx'


def cli(*args, src='en-US', dst='zh-CN', q='air filter', files=(SAMPLE,)):
    return subprocess.run([sys.executable, '-B', str(ROOT/'concord.py'), *map(str, files),
                           '--from', src, '--to', dst, '-q', q, *map(str, args)],
                          capture_output=True, text=True, encoding='utf-8')


class ConcordTest(unittest.TestCase):
    def test_nested_mixed_content(self):
        seg = ET.fromstring('<seg>De<bpt>&lt;b&gt;</bpt>co<hi>dé</hi>r<ept>&lt;/b&gt;</ept> '
                            'A<ph>a<sub>hidden</sub>b</ph>B &amp; C</seg>')
        self.assertEqual(visible(seg), 'Decodér A B & C')

    def test_phrase_boundaries(self):
        rank = Matcher('air', 'phrase', .45).rank
        self.assertIsNone(rank('chair repair'))
        self.assertIsNotNone(rank('repair with ＡＩＲ.'))
        self.assertIsNotNone(Matcher('滤芯', 'phrase', .45).rank('空气滤芯状态'))
        self.assertIsNotNone(Matcher('straße', 'phrase', .45).rank('Strasse'))

    def test_sample_reverse(self):
        p = cli('--format', 'json', '--mode', 'phrase', src='ZH-cn', dst='EN-us', q='空气')
        self.assertEqual(p.returncode, 0, p.stderr)
        report = json.loads(p.stdout)
        self.assertEqual(report['total_hits'], 3)
        by_unit = {r['unit']: r for r in report['results']}
        self.assertEqual(by_unit[1]['target']['text'], 'Remove the air filter.')
        self.assertEqual(by_unit[1]['source']['index'], 1)
        self.assertEqual(by_unit[2]['target']['index'], 1)
        self.assertEqual(by_unit[2]['tuid'], by_unit[5]['tuid'])
        self.assertEqual(report['files'][0]['without_pair'], 1)

    def test_all_same_language_variants_distinct(self):
        xml = '<tmx xmlns="urn:tmx"><body><tu><tuv lang="en"><seg>Open</seg></tuv>' \
              '<tuv lang="de"><prop type="path">a.xlf</prop><seg>Öffnen.</seg></tuv>' \
              '<tuv lang="de"><seg>Offen.</seg></tuv></tu></body></tmx>'
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'m.tmx'
            f.write_text(xml)
            p = cli('--format', 'json', files=(f,), q='open', src='en', dst='de')
            rows = json.loads(p.stdout)['results']
            self.assertEqual([r['target']['index'] for r in rows], [2, 3])
            self.assertEqual(rows[0]['target']['props'][0]['value'], 'a.xlf')

    def test_limit_and_fuzzy(self):
        p = cli('--format', 'json', '--mode', 'fuzzy', '--limit', 1, q='Replace the air filters.')
        report = json.loads(p.stdout)
        self.assertGreater(report['total_hits'], 1)
        self.assertEqual(len(report['results']), 1)
        self.assertEqual(report['results'][0]['unit'], 2)
        self.assertEqual(report['results'][0]['match'], 'fuzzy')
        self.assertEqual(cli('--mode', 'fuzzy', '--min-score', '1', q='Replace the air filters.').returncode, 1)

    def test_multi_file_no_match_and_invalid_query(self):
        p = cli('--format', 'json', files=(SAMPLE, SAMPLE), q='air filter', dst='zh')
        self.assertEqual(p.returncode, 1)
        self.assertEqual(len(json.loads(p.stdout)['files']), 2)
        self.assertEqual(cli(q=' \t ').returncode, 2)
        self.assertEqual(cli('--min-score', 'nan').returncode, 2)

    def test_failed_second_file_preserves_export(self):
        with tempfile.TemporaryDirectory() as d:
            report, broken = Path(d)/'out.tsv', Path(d)/'broken.tmx'
            report.write_text('keep me')
            broken.write_text('<tmx><body><tu/>')
            result = cli('-o', report, files=(SAMPLE, broken))
            self.assertEqual(result.returncode, 2)
            self.assertIn(str(broken), result.stderr)
            self.assertEqual(report.read_text(), 'keep me')

    def test_input_alias_protection(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'input.tmx'
            f.write_bytes(SAMPLE.read_bytes())
            target = Path(d)/'alias'
            os.link(f, target)
            self.assertEqual(cli('-o', target, files=(f,)).returncode, 2)
            self.assertEqual(f.read_bytes(), SAMPLE.read_bytes())

    def test_tsv_roundtrip(self):
        result = cli('--mode', 'phrase', '--format', 'tsv')
        rows = list(csv.DictReader(io.StringIO(result.stdout), dialect='excel-tab'))
        self.assertEqual(len(rows), 3)
        first = rows[0]
        self.assertEqual(first['target'], '空气滤芯状态')
        self.assertEqual(json.loads(first['unit_props'])[0]['value'], 'ui/status.md')
