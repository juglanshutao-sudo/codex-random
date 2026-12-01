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

    def test_subflows_reopen_original_and_ignore_native_code(self):
        path = ROOT / 'examples/captions.tmx'
        args = dict(files=(path,), src='en', dst='fr', q='Filter diagram')
        self.assertEqual(cli('--mode', 'phrase', **args).returncode, 1)
        result = cli('--scope', 'subflows', '--mode', 'phrase', '--format', 'json', **args)
        report = json.loads(result.stdout)
        self.assertEqual([(r['unit'], r['hit']['index']) for r in report['results']], [(1, 2), (2, 1)])
        units = ET.parse(path).findall('body/tu')
        for row in report['results']:
            tuv = units[row['unit'] - 1].findall('tuv')[row['source']['index'] - 1]
            selected = tuv.findall('.//sub')[row['hit']['index'] - 1]
            self.assertEqual(selected.text, row['hit']['text'])
        self.assertEqual(report['results'][0]['target']['subflows'],
                         ['Schéma du filtre', 'Schéma du ventilateur'])
        self.assertEqual(report['results'][1]['source']['text'], '')
        bad = dict(args, q='img')
        self.assertEqual(cli('--scope', 'both', '--mode', 'phrase', **bad).returncode, 1)
        rows = cli('--scope', 'both', '--mode', 'phrase', '--format', 'tsv', **args)
        result_rows = list(csv.DictReader(io.StringIO(rows.stdout), dialect='excel-tab'))
        self.assertEqual([r['hit_subflow'] for r in result_rows], ['2', '1'])
        self.assertEqual(result_rows[1]['hit_text'], 'Filter diagram')

    def test_reverse_subflow_and_shared_terms_stay_distinct(self):
        path = ROOT / 'examples/captions.tmx'
        result = cli('--scope', 'both', '--mode', 'phrase', '--format', 'json',
                     files=(path,), src='fr', dst='en', q='du filtre')
        rows = json.loads(result.stdout)['results']
        self.assertEqual([(r['unit'], r['hit']['index']) for r in rows], [(2, 1), (1, 1)])
        self.assertEqual(rows[1]['target']['subflows'], ['Fan diagram', 'Filter diagram'])

    def test_tsv_preserves_internal_cr_lf_and_tab(self):
        xml = ('<tmx><body><tu><tuv lang="en"><seg>Open</seg></tuv>'
               '<tuv lang="fr"><seg>ou&#13;v&#10;r&#9;ir</seg></tuv></tu></body></tmx>')
        with tempfile.TemporaryDirectory() as folder:
            path, export = Path(folder)/'input.tmx', Path(folder)/'result.tsv'
            path.write_text(xml)
            self.assertEqual(cli('--format', 'tsv', '-o', export, src='en', dst='fr',
                                 q='open', files=(path,)).returncode, 0)
            with export.open(newline='', encoding='utf-8') as stream:
                rows = list(csv.DictReader(stream, dialect='excel-tab'))
            self.assertEqual([row['target'] for row in rows], ['ou\rv\nr\tir'])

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

    def test_localized_properties_survive_public_exports(self):
        xml = ('<tmx><body><tu><prop type="source" xml:lang="en">Owner</prop>'
               '<prop type="source" xml:lang="fr" o-encoding="UTF-8">Auteur</prop>'
               '<tuv xml:lang="en"><seg>Open</seg></tuv>'
               '<tuv xml:lang="fr"><prop type="unit" lang="fr">Livre</prop>'
               '<seg>Ouvrir</seg></tuv></tu></body></tmx>')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'props.tmx'
            path.write_text(xml)
            args = dict(files=(path,), q='Open', src='en', dst='fr')
            item = json.loads(cli('--format', 'json', **args).stdout)['results'][0]
            self.assertEqual([p['lang'] for p in item['props']], ['en', 'fr'])
            self.assertEqual(item['props'][1]['o-encoding'], 'UTF-8')
            self.assertEqual(item['target']['props'][0]['lang'], 'fr')
            tab = cli('--format', 'tsv', **args)
            row = next(csv.DictReader(io.StringIO(tab.stdout), dialect='excel-tab'))
            self.assertEqual(json.loads(row['unit_props']), item['props'])
            self.assertEqual(json.loads(row['target_props']), item['target']['props'])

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
