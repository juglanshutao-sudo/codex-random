"""V2 acceptance cases, using the reviewer's independent input through the CLI."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def table(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


class ReviewCases(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.out = Path(d.name) / 'proof'
        run = subprocess.run([sys.executable, str(ROOT/'lapidary.py'),
                              str(ROOT/'examples/review-crossing.xml'), '--out', str(self.out)],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 1, run.stderr)
        self.lines = table(self.out/'lines.tsv')
        self.marks = table(self.out/'marks.tsv')
        self.warnings = table(self.out/'diagnostics.tsv')
        self.proof = (self.out/'proof.txt').read_text().splitlines()[1:]

    def test_nested_break_reanchors_tail(self):
        lines = {r['line']: (r, proofline) for r, proofline in zip(self.lines, self.proof)}
        self.assertIn('4', lines)
        self.assertIn('/hi[1]/lb[1]', lines['4'][0]['path'])
        self.assertIn('⟪review⟫V', lines['4'][1])
        self.assertNotIn('V', lines['3'][1])
        self.assertIn('W', lines['5'][1])
        self.assertEqual([r['line'] for r in self.marks if r['element']=='hi'], ['3','4'])
        self.assertIn('hi', self.warnings[0]['message'])

    def test_ambiguous_line_in_alternative(self):
        self.assertEqual([r['line'] for r in self.lines], ['2','3','4','5','6','?','9'])
        self.assertNotIn('Y', self.proof[4])
        self.assertIn('Y', self.proof[5])
        self.assertIn('/app[1]', self.lines[5]['path'])
        self.assertIn('uncertain', self.warnings[-1]['message'])
        self.assertIn('Z', self.proof[6])

    def test_choice_branch_evidence(self):
        pair = [(r['element'],r['content'],r['path'].split('/')[-1]) for r in self.marks if r['line']=='2']
        self.assertIn(('abbr','PR','abbr[1]'), pair)
        self.assertIn(('expan','PraeR','expan[1]'), pair)
        self.assertNotIn('PRPraeR', [r[1] for r in pair])


if __name__ == '__main__':
    unittest.main()
