"""Review regressions and evidence-format checks at the command boundary."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from peg import Grammar, evaluate
from witness import compare

ROOT = Path(__file__).resolve().parent
LEAF = tuple(ROOT / 'examples' / f'leaf.{side}.peg' for side in ('old', 'new'))


def cli(*args):
    return subprocess.run([sys.executable, '-B', str(ROOT / 'witness.py'), *map(str, args)],
                          text=True, capture_output=True)


class ReviewRegressions(unittest.TestCase):
    def test_leaf_and_epsilon_review(self):
        pair = [Grammar(path.read_text()) for path in LEAF]
        public = set(pair[0].rules) | set(pair[1].rules)
        report = compare(pair, public, '🍂x', 3, 15)
        self.assertEqual(report['differences'], {'added': 1, 'removed': 1, 'tree': 1})
        self.assertEqual({k: (w['input'], w['rank']) for k, w in report['witnesses'].items()},
                         {'added': ('🍂x', 6), 'removed': ('', 1), 'tree': ('🍂', 3)})
        self.assertEqual(compare(pair, set(), '🍂x', 3, 15)['differences']['tree'], 0)
        partial = compare(pair, public, '🍂x', 3, 5)
        self.assertEqual((partial['stop'], partial['complete_through'], partial['levels'][-1]['checked']),
                         ('budget', 1, 2))
        self.assertNotIn('added', partial['witnesses'])
        with TemporaryDirectory() as tmp:
            suite = Path(tmp) / 'leaf.json'
            changed = Path(tmp) / 'changed.peg'
            self.assertEqual(cli('compare', *LEAF, '--alphabet', '🍂x', '--max-length', 3,
                                 '--cases', suite).returncode, 0)
            self.assertEqual(cli('replay', *LEAF, suite).returncode, 0)
            changed.write_text(LEAF[1].read_text().replace('Twin / Plain', 'Plain / Twin'))
            retry = cli('replay', LEAF[0], changed, suite)
            self.assertEqual(retry.returncode, 1)
            self.assertIn("FAIL new '🍂x'", retry.stdout)

    def test_replay_rejects_false_category_and_numeric_boolean(self):
        with TemporaryDirectory() as tmp:
            casefile = Path(tmp) / 'leaf.json'
            result = cli('compare', *LEAF, '--alphabet', '🍂x', '--max-length', 2,
                         '--cases', casefile)
            self.assertEqual(result.returncode, 0)
            suite = json.loads(casefile.read_text())
            added = next(case for case in suite['cases'] if case['kind'] == 'added')
            added['kind'] = 'removed'
            casefile.write_text(json.dumps(suite))
            self.assertEqual(cli('replay', *LEAF, casefile).returncode, 2)
            added['kind'] = 'added'
            added['new']['accepted'] = 1
            casefile.write_text(json.dumps(suite))
            self.assertEqual(cli('replay', *LEAF, casefile).returncode, 2)

    def test_predicate_checks_recognition_without_allocating_an_invisible_tree(self):
        chain = ['N0 <- ""'] + [f'N{i} <- N{i-1} N{i-1}' for i in range(1, 13)]
        g = Grammar('\n'.join(['S <- &N12 "x"'] + chain))
        result = evaluate(g, 'x', set(g.rules))
        self.assertEqual(result['tree'], [{'name': 'S', 'span': [0, 1], 'children': []}])
        self.assertTrue(result['accepted'])
        # A rule may be reached first in a predicate and then in a visible context.
        g = Grammar('S <- &Item Item\nItem <- "x"')
        tree = evaluate(g, 'x', set(g.rules))['tree']
        self.assertEqual(tree[0]['children'][0]['name'], 'Item')
