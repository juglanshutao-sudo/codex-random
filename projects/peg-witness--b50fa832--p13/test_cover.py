from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from peg import Grammar
from test_revision import ROOT, cli
from witness import compare

QUOTED = tuple(ROOT / 'examples' / f'quoted.{s}.peg' for s in ('old', 'new'))


class BoundedCover(unittest.TestCase):
    def test_weighted_search_matches_raw_enumeration(self):
        from cover import make_cover
        grammars = [
            ('S <- (A / B)*\nA <- "a"\nB <- !A .', 'S <- (B / A)*\nA <- "a"\nB <- .'),
            ('S <- "ab" / .', 'S <- "ba" / .'),
            ('S <- X? !.\nX <- &. . X?', 'S <- .+'),
            ('S <- "x" / .', 'S <- "x" / .'),
        ]
        for old, new in grammars:
            pair = [Grammar(old), Grammar(new)]
            public = set(pair[0].rules) | set(pair[1].rules)
            # Ordinary characters can straddle literal symbols in lexical order.
            alphabet = '🍂b!za'
            with self.subTest(old=old, new=new):
                plain = compare(pair, public, alphabet, 4, 100000)
                cover = make_cover(pair, public, alphabet, 4, 100000)
                self.assertEqual(cover['differences'], plain['differences'])
                self.assertEqual(cover['witnesses'], plain['witnesses'])
                self.assertEqual(cover['concrete_inputs'], plain['checked'])
                self.assertEqual(sum(r['concrete_inputs'] for r in cover['levels']), plain['checked'])

    def test_quoted_field_against_independent_character_scanner(self):
        from cover import make_cover
        alphabet = sorted('"\\ab')
        pair = [Grammar(path.read_text()) for path in QUOTED]
        result = make_cover(pair, {'Field', 'Text', 'Esc'}, ''.join(alphabet), 6, 2000)
        counts = dict(added=0, removed=0, tree=0)
        first = {}

        def tokens(text, escapes):
            if not text.startswith('"'):
                return None
            pos, sequence = 1, []
            while pos < len(text):
                if text[pos] == '"':
                    return sequence if pos == len(text) - 1 else None
                if escapes and text[pos] == '\\':
                    if pos + 1 == len(text):
                        return None
                    sequence.append(('Esc', pos, pos + 2))
                    pos += 2
                else:
                    sequence.append(('Text', pos, pos + 1))
                    pos += 1
            return None

        for length in range(7):
            for letters in product(alphabet, repeat=length):
                word = ''.join(letters)
                a, b = tokens(word, False), tokens(word, True)
                if a == b:
                    continue
                kind = 'added' if a is None else 'removed' if b is None else 'tree'
                counts[kind] += 1
                first.setdefault(kind, word)
        self.assertEqual(counts, result['differences'])
        self.assertEqual(first, {k: w['input'] for k, w in result['witnesses'].items()})

    def test_certificate_replay_tampering_and_expand_limit(self):
        with TemporaryDirectory() as tmp:
            cert = Path(tmp) / 'certificate.json'
            args = ('cover', *QUOTED, '--alphabet', '"\\ab', '--max-length', 4,
                    '--public', 'Field,Text,Esc', '--json', cert)
            result = cli(*args)
            self.assertEqual(result.returncode, 0, result.stderr)
            original = cert.read_text()
            report = json.loads(original)
            self.assertEqual(report['representatives_checked'], 121)
            self.assertEqual(report['concrete_inputs'], 341)
            self.assertTrue(all(n > 0 for n in report['differences'].values()))
            checked = cli('verify-cover', *QUOTED, cert, '--expand')
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertIn('341 concrete', checked.stdout)
            for field in ('count', 'type', 'source', 'partition', 'rank'):
                c = json.loads(original)
                if field == 'count':
                    c['levels'][3]['differences']['removed'] += 1
                if field == 'type':
                    c['levels'][0]['concrete_inputs'] = True
                if field == 'source':
                    c['grammars'][0]['sha256'] = '0' * 64
                if field == 'partition':
                    c['classes'][-1] += '!'
                if field == 'rank':
                    c['witnesses']['added']['rank'] += 1
                cert.write_text(json.dumps(c))
                with self.subTest(field=field):
                    self.assertEqual(cli('verify-cover', *QUOTED, cert).returncode, 1)
            cert.write_text(original)
            result = cli(*args, '--budget', 120)
            self.assertEqual(result.returncode, 2)
            self.assertIn('121', result.stderr)
            self.assertEqual(cert.read_text(), original)
            large = cli('cover', *QUOTED, '--alphabet', 'abcdefghijklm', '--max-length', 5, '--json', cert)
            self.assertEqual(large.returncode, 0, large.stderr)
            self.assertEqual(cli('verify-cover', *QUOTED, cert).returncode, 0)
            self.assertEqual(cli('verify-cover', *QUOTED, cert, '--expand').returncode, 2)

    def test_full_equivalence_in_domain_and_larger_counterexample(self):
        with TemporaryDirectory() as tmp:
            cert = Path(tmp) / 'bound.json'
            base = ('cover', *QUOTED, '--alphabet', '"\\ab', '--public', 'Field,Esc,Text', '--json', cert)
            result = cli(*base, '--max-length', 2)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(cert.read_text())['differences'], dict(added=0, removed=0, tree=0))
            result = cli(*base, '--max-length', 3)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(cert.read_text())['witnesses']['removed']['input'], '"\\"')
            result = cli('inspect', *QUOTED, '"\\a"', '--public', 'Field,Text,Esc')
            self.assertIn('First differing public node', result.stdout)
            self.assertIn('Text [1,2)', result.stdout)
            self.assertIn('Esc [1,3)', result.stdout)
