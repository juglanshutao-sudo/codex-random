"""Run offline: python -B -m unittest discover -s tests -v"""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import relay as r
from src.edition import plaintext, printed

EX = ROOT/'examples'


def read(name):
    return json.loads((EX/name).read_text())


class RelayTests(unittest.TestCase):
    def setUp(self):
        self.base = read('baseline.json')
        self.nell, self.kit = read('nell.json'), read('kit.json')
        self.edition = read('edition/baseline.json')

    def test_canonical_shuffled_replay_and_conflicts(self):
        a = r.merge(self.base, [self.nell, self.kit])
        b = r.merge(self.base, [self.kit, self.nell, self.kit])
        self.assertEqual(a, b)
        vals, _, pending = r.readout(a)
        self.assertEqual(set(pending), {'word.A', 'envoi.profile', 'I.1', 'VII.1'})
        self.assertEqual([vals[k] for k in ['II.2','V.3']],
                         [self.kit['entries']['II.2'], self.nell['entries']['V.3']])

    def test_exhaustive_single_field_truth_table(self):
        # Each of the nine pairs over unchanged, deletion and revision, in both orders.
        key = 'I.2'
        for left in (self.base['fields'][key], '', 'different'):
            for right in (self.base['fields'][key], '', 'different'):
                with self.subTest(left=left, right=right):
                    self.nell['entries'][key], self.kit['entries'][key] = left, right
                    a = r.merge(self.base, [self.nell, self.kit])
                    b = r.merge(self.base, [self.kit, self.nell])
                    self.assertEqual(a, b)
                    vals, credits, pending = r.readout(a)
                    old = self.base['fields'][key]
                    if left != right and old not in (left, right):
                        self.assertEqual(pending[key], {'base': old, 'authors': {'Kit Vale': right, 'Nell Ward': left}})
                    else:
                        self.assertEqual(vals[key], right if left == old else left)
                        if old != left == right:
                            self.assertEqual(set(credits[key]), {'Kit Vale', 'Nell Ward'})

    def test_foreign_base_duplicate_author_unknown_key(self):
        for change in ('baseline', 'key', 'author'):
            with self.subTest(change=change):
                other = copy.deepcopy(self.kit)
                if change == 'baseline':
                    other['baseline'] = 'foreign'
                elif change == 'key':
                    other['entries']['VIII.2'] = 'foreign'
                else:
                    other['author'] = self.nell['author']
                with self.assertRaises(ValueError):
                    r.merge(self.base, [self.nell, other])

    def test_token_conformance(self):
        vals = self.edition['fields'].copy()
        for candidate, accepted in [('Who rang that BELL?!”', True),
                                    ('doorbell', False), ('dinner-bell', False),
                                    ("bell’s", False), ('', False)]:
            vals['I.1'] = candidate
            self.assertEqual(not r.diagnostics(vals), accepted)
        self.assertEqual(r.tokens("Trompe-l’œil"), ["trompe-l'œil"])
        self.assertEqual(r.tokens('e\u0301CUME,'), ['écume'])

    def test_envoi_role_and_profile(self):
        vals = self.edition['fields'].copy()
        vals['VII.1'] = 'First comes the salt and last the mud.'
        issues = r.diagnostics(vals)
        self.assertEqual(len(issues), 2)
        self.assertTrue(all('VII.1' in item for item in issues))
        for name, pairs in r.PROFILES.items():
            words = {a: vals['word.'+a] for a in r.LETTERS}
            vals['envoi.profile'] = name
            for i, (a, b) in enumerate(pairs, 1):
                vals[f'VII.{i}'] = f'{words[a]} then {words[b]}.'
            self.assertEqual(r.diagnostics(vals), [])
        with self.assertRaises(ValueError):
            r.field_ok('envoi.profile', 'unknown')

    def test_hybrid_word_collision_and_tampered_archive(self):
        s = r.merge(self.base, [self.nell, self.kit])
        r.decide(s, 'word.A', 'Editor', 'edit', 'Mud')
        self.assertTrue(any('各不相同' in item for item in r.diagnostics(r.readout(s)[0])))
        r.decide(s, 'I.1', 'Editor', 'base')
        s['history'][-1]['value'] = 'other'
        with self.assertRaises(ValueError):
            r.session_ok(s)

    def test_final_manuscript_and_next_round(self):
        s = r.session_ok(read('edition/session.json'))
        b = r.finalize(s)
        self.assertEqual(b, self.edition)
        self.assertEqual(plaintext(b), (EX/'edition/manuscript.txt').read_text())
        self.assertEqual(printed(b), (EX/'edition/reading.html').read_text())
        second = r.deal(b, 'Third poet', ['VII'])
        self.assertEqual(set(second['entries']), {'VII.1', 'VII.2', 'VII.3'})
        self.assertEqual(r.finalize(r.merge(b, [second])), b)
        self.assertEqual(len(r.LINES), 39)
        self.assertEqual(r.ORDERS, ['ABCDEF','FAEBDC','CFDABE','ECBFAD','DEACFB','BDFECA'])

    def test_cli_handoff_atomic_validation_and_undo(self):
        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            def invoke(*args, code=0):
                p = subprocess.run([sys.executable, str(ROOT/'relay.py'), *map(str, args)],
                                   capture_output=True, text=True)
                self.assertEqual(p.returncode, code, p.stderr)
                return p.stdout
            b, p, q, s = [d/n for n in ['base', 'author-a', 'author-b', 'session']]
            invoke('new', b, '--title', 'Tide', '--author', 'Ed', '--words', *'one two three four five six'.split())
            invoke('deal', b, p, '--parts', 'I', '--author', 'A')
            invoke('deal', b, q, '--parts', 'I', '--author', 'B')
            orig = p.read_bytes()
            invoke('write', p, 'II.1', 'outside', code=2)
            self.assertEqual(orig, p.read_bytes())
            invoke('write', p, 'I.1', 'left one')
            # Simulates a second author editing only the UTF-8 packet with another editor.
            packet = json.loads(q.read_text())
            packet['entries']['I.1'] = 'right one'
            q.write_text(json.dumps(packet))
            invoke('merge', b, s, q, p)
            before = s.read_bytes()
            invoke('resolve', s, 'I.1', '--editor', 'Ed', '--author', 'Absent', code=2)
            self.assertEqual(s.read_bytes(), before)
            invoke('publish', s, d/'premature', code=2)
            self.assertFalse((d/'premature').exists())
            invoke('resolve', s, 'I.1', '--base', '--editor', 'Ed')
            self.assertEqual(json.loads(invoke('show', s, 'I.1'))['accepted'], '')
            invoke('undo', s)
            show = json.loads(invoke('show', s, 'I.1'))
            self.assertTrue(show['pending'])
            self.assertEqual(show['withdrawn_decisions'][0]['mode'], 'base')
            self.assertEqual(json.loads(invoke('status', s, '--json'))['conflicts']['I.1']['authors'],
                             {'A': 'left one', 'B':'right one'})
            self.assertFalse(list(d.glob('*.relay-lock')))


if __name__ == '__main__':
    unittest.main()
