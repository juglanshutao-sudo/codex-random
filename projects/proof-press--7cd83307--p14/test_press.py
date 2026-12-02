from itertools import permutations
from pathlib import Path
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

from score import Parser, apply, compile_rows, identity, notation, power, then
from press import validate

BASE = Path(__file__).resolve().parent


class ScoreTest(unittest.TestCase):
    def test_noncommuting_and_inverse(self):
        p = Parser('(1 2 3) > flip(3:4)', 5).parse()
        self.assertEqual(''.join(apply(p, 'ABCDE')), 'CADBE')
        self.assertEqual(''.join(apply(power(p, -1), 'CADBE')), 'ABCDE')
        self.assertEqual(Parser('[(1 2 3) > (3 4)]^-3', 5).parse(), power(p, -3))
        self.assertEqual(Parser('flip(2:5)^0', 5).parse(), identity(5))

    def test_every_permutation_of_five(self):
        for p in permutations(range(5)):
            self.assertEqual(Parser(notation(p), 5).parse(), p)
            self.assertEqual(then(p, power(p, -1)), identity(5))

    def test_stage_aware_closure_and_guard(self):
        swap = Parser('(1 2)', 2).parse()
        self.assertEqual(compile_rows([swap, swap])[0], 1)
        p = Parser('(1 2 3 4 5) > (6 7 8 9) > (10 11 12)', 12).parse()
        with self.assertRaisesRegex(ValueError, '300 rows'):
            compile_rows([p] + [identity(12)] * 4)

    def test_invalid(self):
        for s in ['(0)', '(13)', '(1 2 1)', '(1 2)(3 4)', 'flip(5:2)', '[]', 'a', '(1)^-', '[()']:
            with self.subTest(s=s), self.assertRaises(ValueError):
                Parser(s, 12).parse()
        d = json.loads((BASE / 'examples/undertow.json').read_text())
        d['tiles'][0]['turn'] = True
        with self.assertRaises(ValueError):
            validate(d)

    def test_cli_rebuild_readback(self):
        def cli(*args):
            return subprocess.run([sys.executable, '-B', str(BASE/'press.py'), *args], capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'edition'
            a = cli('build', BASE/'examples/undertow.json', out)
            self.assertEqual(a.returncode, 0, a.stderr)
            self.assertIn('16 rows', a.stdout)
            self.assertEqual(cli('build', BASE/'examples/undertow.json', out).returncode, 2)
            for item in out.glob('*.svg'):
                root = ET.parse(item).getroot()
                self.assertTrue(root.tag.endswith('svg'))
            self.assertEqual((out/'source.json').read_bytes(), (BASE/'examples/undertow.json').read_bytes())
            ledger = out/'ledger.csv'
            with ledger.open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[0]['to_ids'], '2 1 4 3 6 5 8 7')
            self.assertEqual(rows[-1]['to_ids'], '1 2 3 4 5 6 7 8')
            self.assertEqual(cli('rewind', ledger).returncode, 0)
            ledger.write_text(ledger.read_text().replace('2 1 4 3 6 5 8 7', '2 2 4 3 6 5 8 7', 1))
            self.assertEqual(cli('rewind', ledger).returncode, 2)


if __name__ == '__main__':
    unittest.main()
