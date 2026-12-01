#!/usr/bin/env python3
"""Offline verification. Independent PO decoder, MO compiler and lookup oracle."""
import gettext
import io
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from catalog import migrate
from rules import Diagnostic, Rule, evaluate, relation
from vendor import polib
from triage import worksheet

ROOT = Path(__file__).resolve().parent
SRC = (ROOT / 'samples/source.po').read_bytes()
PERMUTED = 'nplurals=2; plural=(n == 1 ? 1 : 0);'
CHANGED = 'nplurals=2; plural=(n % 10 == 1 ? 0 : 1);'


class RuleTests(unittest.TestCase):
    def test_selector_oracle(self):
        expressions = [
            'n != 1', 'n%3', '!(n % 2)', '0',
            'n%10 == 1 && n%100 != 11 ? 0 : n%10 >= 2 && n%10 <= 4 && (n%100 < 10 || n%100 >= 20) ? 1 : 2',
            '(10 >= n || n%13 < 2) ? n%3 : (n%2 == 0 ? 1 : 2)',
            'n != 1 ? (n == 10001 ? 0 : 2) : 1',
        ]
        rng = random.Random(86420)
        counts = list(range(201)) + [10000, 10001, 10002] + [rng.randrange(10**14) for _ in range(120)]
        for expression in expressions:
            rule = Rule.read(f'nplurals=3; plural={expression};')
            oracle = gettext.c2py(expression)
            for n in counts:
                self.assertEqual(evaluate(rule.ast, n), oracle(n), (expression, n))
                if n >= rule.start:
                    self.assertEqual(oracle(n), oracle(n + rule.period), (expression, n))

    def test_joint_period_and_minimality(self):
        old = Rule.read('nplurals=3; plural=n%3;')
        new = Rule.read('nplurals=2; plural=n == 29 ? 0 : n%2;')
        proof = relation(old, new)
        self.assertEqual((proof['tail_start'], proof['tail_period']), (30, 6))
        expected = {}
        for n in range(360):
            expected.setdefault((n % 3, 0 if n == 29 else n % 2), n)
        self.assertEqual({(e['old'], e['new']): e['least_n'] for e in proof['edges']}, expected)

    def test_sparse_exception(self):
        old = Rule.read('nplurals=2; plural=n!=1;')
        new = Rule.read('nplurals=2; plural=n==10001 ? 0 : n!=1;')
        self.assertIn({'old': 1, 'new': 0, 'least_n': 10001}, relation(old, new)['edges'])

    def test_unsupported_and_invalid(self):
        for expression in ('n*n','n+1','n/2','n%0','n%n','n','n>n%2','01','(n','!','n > 9 ? 1','1 & 1','n%10)','n=1','n==10; bogus', 'expression'):
            with self.subTest(expression=expression), self.assertRaises(Diagnostic):
                Rule.read(f'nplurals=2; plural={expression};')
        for rule, message in [('n%97 == 0 && n%1009 == 0 && n%2', 'cap'), ('n>=100000', 'cap'), ('n%3', 'n=2')]:
            with self.subTest(rule=rule), self.assertRaisesRegex(Diagnostic, message):
                migrate(SRC, f'nplurals=2; plural={rule};')


class OutputTests(unittest.TestCase):
    def test_golden_and_runtime(self):
        old_po = polib.pofile(SRC.decode())
        old_mo = gettext.GNUTranslations(io.BytesIO(old_po.to_binary()))
        for name, declaration in [('permuted', PERMUTED), ('changed', CHANGED)]:
            result, report = migrate(SRC, declaration)
            golden = ROOT / 'samples' / name
            self.assertEqual(result, (golden / 'candidate.po').read_bytes())
            self.assertEqual(report, json.loads((golden / 'review.json').read_text()))
            self.assertEqual(worksheet(report), (golden / 'triage.txt').read_text())
            po = polib.pofile(result.decode())
            self.assertEqual(po.metadata, {**old_po.metadata, 'Plural-Forms': declaration})
            self.assertEqual(str(po[0]), str(old_po[0]))
            self.assertEqual(str(po[-1]), str(old_po[-1]))
            self.assertEqual(po[1].msgctxt, old_po[1].msgctxt)
            self.assertEqual(po[1].occurrences, old_po[1].occurrences)
            self.assertEqual(po[1].previous_msgid, old_po[1].previous_msgid)
            self.assertEqual(set(po[1].flags), {'python-format'} | ({'fuzzy'} if name == 'changed' else set()))
            target_mo = gettext.GNUTranslations(io.BytesIO(po.to_binary()))
            for context in (['cart', 'manifest'] if name == 'permuted' else ['manifest']):
                for n in [0, 1, 2, 101, 11, 100001]:
                    key = (context, '%d item', '%d items', n)
                    self.assertEqual(old_mo.npgettext(*key), target_mo.npgettext(*key))
            self.assertEqual(po[3].msgstr_plural, {0: '', 1: ''})
            self.assertTrue(po[3].fuzzy)
            if name == 'changed':
                d = report['entries'][0]['slots'][0]
                self.assertEqual(d['status'], 'conflict')
                self.assertEqual([(x['least_n'], x['text']) for x in d['candidates']], [(1, '%d parcel'), (11, '%d parcels')])
                self.assertTrue(d['split_review'])
                self.assertFalse(report['entries'][1]['candidate_fuzzy'])
                self.assertEqual(report['entries'][3]['slots'][0]['status'], 'source_incomplete')

    def test_fuzzy_flags_across_blank_lines(self):
        src = SRC.replace(b'#, python-format\n#|', b'#, python-format, fuzzy\n\n#|')
        result, report = migrate(src, PERMUTED)
        assert report['entries'][0]['context'] == 'cart'
        entry = report['entries'][0]
        self.assertTrue(entry['candidate_fuzzy'])
        self.assertEqual([s['status'] for s in entry['slots']], ['source_fuzzy'] * 2)
        self.assertEqual(entry['source_slots'], {'0': '%d parcel', '1': '%d parcels'})
        for data in [src, result]:
            po = polib.pofile(data.decode())
            item = po.find('%d item', msgctxt='cart')
            self.assertEqual(set(item.flags), {'fuzzy', 'python-format'})
            self.assertEqual(item.occurrences, [('cart.py', '37')])
            self.assertEqual(item.previous_msgid, 'one item')
            translations = gettext.GNUTranslations(io.BytesIO(po.to_binary()))
            self.assertEqual(translations.npgettext('cart', '%d item', '%d items', 11), '%d items')
        for space in (b'\n', b'\n\n', b'   \n'):
            with self.assertRaisesRegex(Diagnostic, 'fuzzy catalog header'):
                migrate(b'#, fuzzy\n' + space + SRC, PERMUTED)

    def test_polish_release_triage(self):
        source = ROOT / 'samples/polish.po'
        rule = (ROOT / 'samples/polish-new.txt').read_text().strip()
        golden = ROOT / 'samples/polish-upgrade'
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'result'
            subprocess.run([sys.executable, '-B', str(ROOT / 'bridge.py'), str(source),
                            '--rule', rule, '--out', str(out)], capture_output=True, check=True)
            for name in ('candidate.po', 'review.json', 'triage.txt'):
                self.assertEqual((out / name).read_bytes(), (golden / name).read_bytes())
            output = polib.pofile(str(out / 'candidate.po'))
            self.assertTrue(output.find('file').fuzzy)
            self.assertFalse(output.find('unit').fuzzy)
            mo = gettext.GNUTranslations(io.BytesIO(output.to_binary()))
            for n in (0, 1, 2, 12, 114, 100000013):
                self.assertEqual(mo.npgettext('units', 'unit', 'units', n), 'szt.')
            triage = (out / 'triage.txt').read_text()
            self.assertIn('Unresolved slots: 1. Copied slots requiring split review: 3.', triage)
            self.assertIn('n=12  old[1] = "pliki"', triage)
            self.assertNotIn('New slot 0', triage)
        observation = subprocess.check_output([sys.executable, '-B', str(ROOT / 'evidence/polish_baseline.py')])
        self.assertEqual(observation, (ROOT / 'evidence/polish-baseline.txt').read_bytes())
        self.assertIn(b'[12, 13, 14, 112, 113, 114]', observation)
        self.assertIn(b'units: complete=True, header-only string changes for n=0..199: []', observation)

    def test_unreachable_and_missing(self):
        data = SRC.replace(b'msgstr[1] "jours"', b'').replace(b'msgstr[1] ""\n', b'')
        result, report = migrate(data, 'nplurals=3; plural=(n!=1);')
        self.assertEqual(report['entries'][0]['slots'][2]['status'], 'unreachable')
        self.assertEqual(report['entries'][-1]['slots'][1]['candidates'][0]['text'], None)
        self.assertTrue(polib.pofile(result.decode())[1].fuzzy)

    def test_crlf_and_escapes(self):
        data = SRC.replace(b'%d cargo', '%d é\\t\\"X\\"\\\\'.encode()).replace(b'\n', b'\r\n')
        result, report = migrate(data, PERMUTED)
        self.assertNotIn(b'\n', result.replace(b'\r\n', b''))
        self.assertEqual(report['entries'][1]['slots'][0]['output'], '%d é\t"X"\\')

    def test_malformed(self):
        for data in (SRC.replace(b'charset=UTF-8', b'charset=CP1252'),
                     SRC + b'\nmsgid "fare"\nmsgstr ""\n',
                     SRC.replace(b'msgstr[1] "jours"', b'msgstr[2] "oops"'),
                     SRC + b'\nmsgid "dangling"\n',
                     SRC.replace(b'jour"', br'bad\x99"'),
                     b'\xff', SRC.replace(b'jour"', b'jo\0ur"')):
            with self.assertRaises(ValueError):
                migrate(data, CHANGED)

    def test_cli_transaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'new'
            base = [sys.executable, '-B', str(ROOT / 'bridge.py'), str(ROOT / 'samples/source.po'), '--out', str(out)]
            def run(rule):
                return subprocess.run(base + ['--rule', rule], capture_output=True)
            self.assertEqual(run('nplurals=2; plural=n*n;').returncode, 2)
            self.assertEqual(list(Path(tmp).iterdir()), [])
            self.assertEqual(run(PERMUTED).returncode, 0)
            before = (out / 'candidate.po').read_bytes()
            self.assertEqual(run(CHANGED).returncode, 2)
            self.assertEqual(before, (out / 'candidate.po').read_bytes())


if __name__ == '__main__':
    unittest.main(verbosity=2)
