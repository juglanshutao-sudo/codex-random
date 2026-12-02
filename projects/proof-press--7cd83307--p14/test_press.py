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

    def test_carving_sheet_geometry(self):
        from artwork import block_sheet, repeat
        d = json.loads((BASE/'examples/undertow-short.json').read_text())
        moves = validate(d)
        _, rows = compile_rows(moves)
        xml = ET.fromstring(block_sheet(d, '0'*64))
        faces = [el for el in xml.iter() if 'scale(-1 1)' in el.get('transform', '')]
        self.assertEqual(len(faces), len(d['tiles']))
        self.assertEqual([f[0].get('{http://www.w3.org/1999/xlink}href') for f in faces],
                         [f'#t{i}' for i in range(len(d['tiles']))])
        self.assertEqual(ET.fromstring(repeat(d, rows)).get('width'), '120mm')
        for value in (0, True, 25):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate(dict(d, block_mm=value))

    def test_ordered_ledger_metadata_and_source(self):
        from press import rewind
        import io
        from contextlib import redirect_stdout
        with (BASE/'evidence/undertow/ledger.csv').open() as f:
            baseline = list(csv.DictReader(f))
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'ledger.csv'
            for kind in ('pass', 'stage', 'renamed', 'omitted'):
                with self.subTest(kind=kind):
                    rows = [dict(line) for line in baseline]
                    if kind == 'pass':
                        rows[1]['pass'] = '-12'
                    elif kind == 'stage':
                        rows[3]['stage'] = 'Z'
                    elif kind == 'renamed':
                        for line in rows:
                            if line['stage'] == 'I':
                                line['stage'] = 'NEW'
                    else:
                        rows = rows[:-2]
                    with p.open('w', newline='') as f:
                        w = csv.DictWriter(f, fieldnames=rows[0].keys())
                        w.writeheader()
                        w.writerows(rows)
                    if kind == 'renamed':
                        with redirect_stdout(io.StringIO()):
                            rewind(p)
                    with self.assertRaises(ValueError):
                        rewind(p, BASE/'examples/undertow.json')

    def test_layout_respects_wide_input(self):
        from artwork import proof, legend
        d = json.loads((BASE/'examples/undertow.json').read_text())
        d['title'], d['edition'] = 'W' * 30, 'W' * 48
        moves = validate(d)
        period, rows = compile_rows(moves)
        for xml in [next(proof(d, rows, period, '0'*64)), legend(d, moves, '0'*64)]:
            elements = {el.text:el for el in ET.fromstring(xml) if el.tag.endswith('text')}
            for value in [d['title'],d['edition']]:
                node = elements[value]
                bound = float(node.get('x')) + len(value) * 1.25 * float(node.get('font-size'))
                self.assertLessEqual(bound, 195)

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
