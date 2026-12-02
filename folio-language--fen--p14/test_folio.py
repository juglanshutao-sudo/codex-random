import json
from math import log2
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import unicodedata

from folio import paragraphs
from model import Detector, calibrate, documents, fit, ledger

ROOT = Path(__file__).parent.resolve()
EX = ROOT / 'examples'


def run(*args, ok=True):
    result = subprocess.run([sys.executable, '-B', ROOT / 'folio.py', *map(str, args)],
                            capture_output=True, text=True)
    if ok:
        assert result.returncode == 0, result.stderr
    else:
        assert result.returncode == 2 and 'Traceback' not in result.stderr, result.stderr
    return result


class ModelTests(unittest.TestCase):
    def test_hand_calculation_and_normalization(self):
        docs = [{'lang': 'en', 'passages': ['aba']}, {'lang': 'fr', 'passages': ['bab']}]
        model = Detector(fit(docs))
        unigram_a = 2.5 / 131
        unigram_b = 1.5 / 131
        second = (1 + 8 * unigram_b) / 9
        third = (1 + 8 * ((1 + 8 * unigram_a) / 9)) / 9
        expected = -sum(map(log2, (unigram_a, second, third))) / 3
        self.assertAlmostEqual(model.score('aba')['bits_per_byte']['en'], expected)
        self.assertEqual(model.score('Étoile'), model.score(unicodedata.normalize('NFD', 'Étoile')))
        self.assertTrue(all(v > 0 for v in model.score('猫')['bits_per_byte'].values()))

    def test_literal_unicode_separators_in_json_lines(self):
        passages = ['front' + mark + 'back' for mark in ('\u2028', '\u2029', '\u0085')]
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'doc.jsonl'
            rows = [{'id': 'a', 'lang': 'en', 'passages': passages},
                    {'id': 'b', 'lang': 'en', 'passages': ['Last passage']}]
            for ascii_only in (False, True):
                path.write_bytes(('\r\n'.join(json.dumps(r, ensure_ascii=ascii_only)
                                               for r in rows) + '\r\n').encode())
                self.assertEqual(documents(path), rows)

    def test_split_guards(self):
        train = [{'id': 'book', 'passages': [' Bonjour    LECTEUR']}]
        for doc in ({'id': 'book', 'passages': ['else']}, {'id': 'another', 'passages': ['bonjour lecteur']}):
            with self.assertRaises(ValueError):
                ledger([doc], ledger(train))

    def test_no_acceptable_calibration(self):
        row = {'best': 'en', 'margin': 0.0, 'letters': 0, 'bits_per_byte': {'en': 10}}
        with self.assertRaisesRegex(ValueError, 'no candidate'):
            calibrate([('x', tag, row) for tag in ['en', 'fr', 'und']], ['en', 'fr'], .95)

    def test_offsets_in_original_codepoints(self):
        text = '\r\n  É☕\r\nline 2\r\n \r\n木\n'
        parts = list(paragraphs(text))
        self.assertEqual([p for _, _, p in parts], ['  É☕\r\nline 2', '木'])
        self.assertTrue(all(text[a:b] == p for a, b, p in parts))


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.model = self.tmp / 'model.json'
        self.book = self.tmp / 'review.sqlite'
        self.trained = json.loads(run('train', EX / 'train.jsonl', EX / 'calibration.jsonl', self.model).stdout)

    def test_testset_is_unseen_and_repeatable(self):
        other = self.tmp / 'other.json'
        run('train', EX / 'train.jsonl', EX / 'calibration.jsonl', other)
        self.assertEqual(self.model.read_bytes(), other.read_bytes())
        measured = json.loads(run('evaluate', self.model, EX / 'test.jsonl').stdout)
        self.assertEqual((measured['documents'], measured['segments']), (9, 22))
        self.assertIn('overlapping', run('evaluate', self.model, EX / 'train.jsonl', ok=False).stderr)

    def test_optional_per_language_gate_and_evidence(self):
        path = self.tmp / 'per-language.json'
        trained = json.loads(run('train', EX / 'train.jsonl', EX / 'calibration.jsonl',
                                 path, '--policy', 'per-language').stdout)
        effective = trained['rule']['by_language']
        self.assertEqual(set(effective), {'en', 'fr', 'es'})
        self.assertGreater(trained['calibration']['correct_accepted'],
                           self.trained['calibration']['correct_accepted'])
        self.assertGreaterEqual(trained['calibration']['precision_accepted'], .95)
        self.assertEqual(json.loads(path.read_bytes())['model']['schema'], 'folio-model/2')
        self.assertEqual(json.loads(self.model.read_bytes())['model']['schema'], 'folio-model/1')
        run('review', path, EX / 'visitors.txt', self.book)
        rows = [json.loads(line) for line in run('show', self.book).stdout.splitlines()]
        for row in rows:
            self.assertEqual(row['evidence']['applied_rule'], effective[row['evidence']['best']])
        self.assertEqual(rows[4]['suggestion'], 'fr')
        run('edit', self.book, 5, '--label', 'mul', '--note', 'two languages present')
        reopened = json.loads(run('show', self.book, '--segment', 5).stdout)
        self.assertEqual((reopened['suggestion'], reopened['final']), ('fr', 'mul'))

    def test_reopen_revise_restore(self):
        run('review', self.model, EX / 'visitors.txt', self.book)
        rows = [json.loads(line) for line in run('show', self.book).stdout.splitlines()]
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[0]['suggestion'], 'en')
        self.assertIsNone(rows[3]['suggestion'])
        self.assertEqual(set(rows[0]['evidence']['bits_per_byte']), {'en', 'fr', 'es'})
        source = (EX / 'visitors.txt').read_text()
        for row in rows:
            self.assertEqual(source[row['start']:row['end']], row['text'])
        run('edit', self.book, 5, '--label', 'mul', '--note', 'switched')
        revised = json.loads(run('show', self.book, '--segment', 5).stdout)
        self.assertEqual((revised['final'], revised['history'][0]['note']), ('mul', 'switched'))
        run('edit', self.book, 5, '--reset', '--note', 'second review')
        original = json.loads(run('show', self.book, '--segment', 5).stdout)
        self.assertEqual((original['suggestion'], original['final']), (rows[4]['suggestion'], rows[4]['final']))
        self.assertEqual([e['label'] for e in original['history']], ['mul', None])
        self.assertIn('unknown segment', run('edit', self.book, 999, '--label', 'en', ok=False).stderr)

    def test_failed_writes_keep_inputs(self):
        old = self.model.read_bytes()
        self.assertIn('already exists', run('train', EX / 'train.jsonl', EX / 'calibration.jsonl', self.model, ok=False).stderr)
        self.assertEqual(self.model.read_bytes(), old)
        source = self.tmp / 'bad.txt'
        for content in (b'  \n', b'\xff'):
            source.write_bytes(content)
            run('review', self.model, source, self.book, ok=False)
            self.assertFalse(self.book.exists())
        model = json.loads(old)
        model['model']['rule']['min_letters'] += 1
        self.model.write_text(json.dumps(model))
        self.assertIn('checksum', run('review', self.model, EX / 'visitors.txt', self.book, ok=False).stderr)
        self.assertFalse(self.book.exists())


if __name__ == '__main__':
    unittest.main()
