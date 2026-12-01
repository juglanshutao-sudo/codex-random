import copy
import itertools
import json
import random
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import parcel_vote as pv


def fixture(name):
    return pv.parse((ROOT / 'examples' / (name + '.json')).read_bytes())


def direct(ballots, priority):
    """One conventional deterministic election. Physically cross off each loser."""
    remaining = list(priority)
    slips = [(list(row['rank']), Fraction(row['weight'])) for row in ballots]
    while remaining:
        tally = {name: sum(w for rank, w in slips if rank and rank[0] == name)
                 for name in remaining}
        active = sum(tally.values())
        if not active:
            return None
        highest = max(tally, key=tally.get)
        if 2 * tally[highest] > active:
            return highest
        loser = min(remaining, key=tally.get)
        remaining.remove(loser)
        for rank, weight in slips:
            if loser in rank:
                rank.remove(loser)


class ParcelTests(unittest.TestCase):
    def test_published_profiles_and_exhaustion(self):
        for name, result in [('ers22',['Candidate 3']), ('published',['A','B']), ('garden',['Ash','Elm'])]:
            p = fixture(name)
            cert = pv.count(p, 100)
            self.assertTrue(cert['complete'])
            self.assertEqual(cert['confirmed'], result)
            self.assertEqual(pv.verify(p, cert), len(cert['nodes']))
        p = fixture('garden')
        cert = pv.count(p, 2)
        self.assertEqual(cert['nodes']['5']['exhausted'], '5/6')
        self.assertEqual(cert['confirmed'], ['Elm'])
        self.assertEqual(cert['possible_upper'], ['Ash','Elm'])
        self.assertFalse(cert['complete'])

    def test_all_blank_and_zero_ballots(self):
        for slips in [[], [{'weight':'2/3','rank':[]}]]:
            p = pv.parse(json.dumps({'candidates':['A'],'ballots':slips}).encode())
            c = pv.count(p,1)
            self.assertTrue(c['complete'] and c['no_active_terminal'])
            self.assertEqual(c['confirmed'], [])
            self.assertEqual(pv.verify(p,c), 1)

    def test_permutation_oracle(self):
        generator = random.Random(421006)
        for n in range(2,6):
            names = list('ABCDE'[:n])
            for _ in range(24):
                rows = [{'weight':str(Fraction(generator.randrange(1,5),generator.randrange(1,4))),
                         'rank':generator.sample(names,generator.randrange(n+1))}
                        for _ in range(generator.randrange(1,9))]
                p = pv.parse(json.dumps({'candidates':names,'ballots':rows}).encode())
                expected = {direct(rows, order) for order in itertools.permutations(names)} - {None}
                full = pv.count(p,100)
                self.assertEqual(set(full['confirmed']), expected)
                pv.verify(p,full)
                part = pv.count(p,generator.randrange(1,5))
                self.assertTrue(set(part['confirmed']) <= expected <= set(part['possible_upper']))
                pv.verify(p,part)

    def test_reconverging_ties(self):
        names = list('ABCDEF')
        p = pv.parse(json.dumps({'candidates':names,
                                 'ballots':[{'weight':1,'rank':[c]} for c in names]}).encode())
        cert = pv.count(p,63)
        self.assertEqual(len(cert['nodes']), 63)
        self.assertEqual(cert['confirmed'], names)
        self.assertTrue(cert['complete'])
        self.assertEqual(pv.verify(p,cert), 63)
        bounded = pv.count(p,62)
        self.assertFalse(bounded['complete'])
        self.assertEqual(pv.verify(p,bounded), 62)

    def test_certificate_tampering(self):
        p = fixture('published')
        base = pv.count(p,3)
        for path, change in [
            (['nodes','7','edges'], []), (['nodes','7','edges',0,'transfers'], []),
            (['nodes','7','edges',0,'child'], '7'), (['nodes','7','counts','A'], '40'),
            (['nodes','7','exhausted'], '2'), (['nodes','7','active_weight'], '9'),
            (['confirmed'], ['B']), (['complete'], 1), (['frontier'], ['5']),
            (['input_sha256'], 'x'), (['nodes','42'], {}), (['total'], '17')
        ]:
            with self.subTest(path=path):
                cert = copy.deepcopy(base)
                obj = cert
                for part in path[:-1]:
                    obj = obj[part]
                obj[path[-1]] = change
                with self.assertRaises(pv.Invalid):
                    pv.verify(p,cert)

    def test_bad_inputs(self):
        for weight in [True, 0, 1.2, '1.2', '-1', '1/0', 10**18]:
            with self.assertRaises(pv.Invalid):
                pv.parse(json.dumps({'candidates':['A'],'ballots':[{'rank':['A'],'weight':weight}]}).encode())
        for ranking in [['A','A'], 'A', ['B'], [[]]]:
            with self.assertRaises(pv.Invalid):
                pv.parse(json.dumps({'candidates':['A'],'ballots':[{'rank':ranking,'weight':1}]}).encode())
        with self.assertRaises(pv.Invalid):
            pv.parse(b'{"candidates":["A"],"ballots":[],"ballots":[]}')

    def test_cli_roundtrip_and_original_retention(self):
        def run(*args):
            return subprocess.run([sys.executable, str(ROOT/'parcel_vote.py'), *map(str,args)],
                                  capture_output=True)
        with tempfile.TemporaryDirectory() as tmp:
            source, report = Path(tmp)/'input', Path(tmp)/'audit'
            raw = (ROOT/'examples/garden.json').read_bytes()
            source.write_bytes(raw)
            self.assertEqual(run('count',source,'-o',source).returncode,2)
            self.assertEqual(source.read_bytes(),raw)
            self.assertEqual(run('count',source,'-o',report,'--max-states','2').returncode,3)
            self.assertEqual(run('verify',source,report).returncode,0)
            prior = report.read_bytes()
            source.write_bytes(b'{')
            self.assertEqual(run('count',source,'-o',report).returncode,2)
            self.assertEqual(report.read_bytes(),prior)
            source.write_bytes(raw+b' ')
            self.assertEqual(run('verify',source,report).returncode,2)

    def test_bounded_read_and_summary(self):
        import io
        class InputReader(io.BytesIO):
            def open(self, mode):
                return self

            def read(self, n=-1):
                assert n == pv.MAX_PROFILE_BYTES + 1
                return super().read(n)

        with self.assertRaisesRegex(pv.Invalid, '8 MiB'):
            pv.load_profile(InputReader(b'x' * (pv.MAX_PROFILE_BYTES + 1)))
        empty = pv.parse(b'{"candidates":["A"],"ballots":[{"rank":[],"weight":"7/3"}]}')
        self.assertIn('all 7/3 ballot weight exhausted', pv.verified_summary(pv.count(empty,1)))
        partial = pv.count(fixture('garden'), 2)
        self.assertIn('1 unexpanded state(s)', pv.verified_summary(partial))
        self.assertIn('Additional candidates still possible ["Ash"]',pv.verified_summary(partial))

    def test_witness_histories_and_partial_prefixes(self):
        p = fixture('garden')
        report = pv.explain(pv.count(p,2))
        self.assertIn('Unfinished elimination prefixes: 1.', report)
        self.assertIn('1/2 to exhausted', report)
        self.assertIn('1/2 to "Elm"', report)
        self.assertIn('Final | active 3, exhausted 5/6', report)
        names = list('ABCDEF')
        p = pv.parse(json.dumps({'candidates':names,'ballots':[{'weight':1,'rank':[c]} for c in names]}).encode())
        result = pv.explain(pv.count(p,100))
        self.assertIn('Completed elimination histories: 720.', result)
        for name in names:
            self.assertIn(f'Winner {name} | 120 completed', result)
        self.assertIn('Completed elimination histories: 0.', pv.explain(pv.count(p,1)))
