import io
import itertools
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stderr
from engine import alignment, corpus, decode, digest, gate, load, normalize, segments, train
from evaluation import distance, evaluate
from phoneme import main

HERE = Path(__file__).parent


class G2PTests(unittest.TestCase):
    def setUp(self):
        # Deliberately ambiguous: A can come from two segmentations of aa.
        self.table = {'a': {('A',): .7, (): .3}, 'aa': {('A',): .6, ('B', 'B'): .4}}
        self.model = self.table, 2

    def test_conditional_probabilities_against_exhaustive_paths(self):
        result = decode(self.model, 'aa', 16, 16)
        total = gate('aa', 2) + gate('a', 2)**2
        expected = {}
        for x, y in itertools.product(self.table['a'], repeat=2):
            expected[x+y] = expected.get(x+y, 0.) + .78**2*self.table['a'][x]*self.table['a'][y]
        for p, q in self.table['aa'].items():
            expected[p] = expected.get(p, 0.) + .22*q
        self.assertEqual(set(expected), {tuple(c['phones']) for c in result['candidates']})
        for c in result['candidates']:
            self.assertAlmostEqual(c['probability'], expected[tuple(c['phones'])]/total)
            self.assertEqual(''.join(g for g, _ in c['alignment']), 'aa')
            self.assertEqual(sum((p for _, p in c['alignment']), []), c['phones'])
        self.assertAlmostEqual(result['other_mass'], 0.)
        narrow = decode(self.model, 'aa', 1, 1)
        c = narrow['candidates'][0]
        self.assertAlmostEqual(c['probability'], expected[tuple(c['phones'])]/total)
        self.assertAlmostEqual(narrow['other_mass'], 1.-c['probability'])

    def test_unknown_invalid_and_budget(self):
        self.assertEqual(decode(self.model, 'á')['unknown_letters'], ['á'])
        for invalid in ['', 'x#', 'a'*49]:
            with self.assertRaises(ValueError):
                normalize(invalid)
        with self.assertRaises(ValueError):
            decode(self.model, 'a', 2, 3)

    def test_train_from_replacement_corpus_and_word_disjoint_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            tsv = Path(tmp)/'demo.tsv'
            tsv.write_text('BA\tB A\nba\tB A\nba\tP A\nab\tA B\n', encoding='utf8')
            lex = corpus(tsv)
            self.assertEqual(len(lex['ba']), 2)
            blob = train(lex)
            self.assertEqual(blob['train_digest'], digest(lex))
            self.assertTrue(decode(load(json.loads(json.dumps(blob))), 'aba')['candidates'])
            with self.assertRaisesRegex(ValueError, 'overlap'):
                evaluate({'segment': blob}, lex)
            tsv.write_text('broken\n')
            with self.assertRaisesRegex(ValueError, ':1:'):
                corpus(tsv)

    def test_out_of_support_training_sample(self):
        lex = {'a': [('A',)], 'z': [('A','B','C')]}
        with self.assertRaisesRegex(ValueError, 'too many'):
            train(lex)
        model = train(lex, skip_unalignable=True)
        self.assertEqual(model['skipped'], [['z',['A','B','C']]])
        self.assertEqual(model['train_words'], ['a', 'z'])

    def test_reference_accounting_and_cli_error(self):
        self.assertEqual(distance(('AA','B'), ('AH','B','T')), 2)
        lex = {'a': [('A',)]}
        m = train(lex)
        report, rows = evaluate({'segment': m}, {'aa': [('AA',), ('A','A')], 'ü':[('UW',)]})
        self.assertEqual(report['segment']['word_accuracy'], .5)
        self.assertEqual(report['segment']['per'], 1/3)
        self.assertEqual(rows[1]['segment']['edits'], 1)
        err = io.StringIO()
        with redirect_stderr(err), self.assertRaises(SystemExit) as exc:
            main(['predict', str(HERE/'models/segment.json'), 'a#'])
        self.assertEqual(exc.exception.code, 2)
        self.assertIn('alphabetic', err.getvalue())

    def test_packaged_split_and_model(self):
        train_set, test_set = [corpus(HERE/'data'/f'{s}.tsv') for s in ('train', 'heldout')]
        self.assertEqual((len(train_set), len(test_set)), (1600,300))
        self.assertFalse(set(train_set) & set(test_set))
        for file in ('segment','single'):
            blob = json.loads((HERE/'models'/f'{file}.json').read_text())
            self.assertEqual(set(blob['train_words']), set(train_set))
            self.assertEqual(blob['train_digest'], digest(train_set))
            self.assertIn('a', load(blob)[0])


if __name__ == '__main__':
    unittest.main()
