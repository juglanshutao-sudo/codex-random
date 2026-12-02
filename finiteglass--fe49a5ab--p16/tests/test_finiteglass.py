from itertools import combinations_with_replacement, product
import json
from pathlib import Path
import re
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from finiteglass import DFA, compare, minimize, partition, reachable, read_machine, unique_object
from benchmark import blocks, signatures, chain

BASE = Path(__file__).resolve().parents[1]


def words(alphabet, maximum):
    return [word for k in range(maximum + 1) for word in product(alphabet, repeat=k)]


def literal_table(edges, mask, word):
    """Small-machine oracle: numeric 2x2 table, -1 denotes a missing edge."""
    state = 0
    for token in word:
        if state == -1:
            return False
        state = edges[2 * state + int(token == 'b')]
    return state >= 0 and bool(mask & (1 << state))


def tiny(edges, mask):
    rows = {str(q): {token: str(edges[2*q+i]) for i, token in enumerate('ab')
                     if edges[2*q+i] != -1} for q in range(2)}
    return DFA({'states': ['0', '1'], 'alphabet': ['b', 'a'], 'transitions': rows,
                'start': '0', 'accept': [str(q) for q in range(2) if mask & (1 << q)]})


class Checks(unittest.TestCase):
    def test_partial_pair_exhaustion(self):
        # Each completed side has <=3 states. Refining their disjoint union
        # separates inequivalent starts by length <=3+3-2 (if finals differ).
        corpus = words('ab', 4)
        machines = []
        for edges in product((-1, 0, 1), repeat=4):
            for mask in range(4):
                source = tiny(edges, mask)
                language = tuple(literal_table(edges, mask, w) for w in corpus)
                machine = DFA(minimize(source)['machine'])
                self.assertEqual(tuple(machine.replay(w)['accepted'] for w in corpus), language)
                # Short prefixes reach every reachable state; bounded suffix truth tables
                # distinguish all inequivalent residuals in any <=3-state completed input.
                short = words('ab', 2)
                residuals = {tuple(literal_table(edges, mask, p+s) for s in short) for p in short}
                self.assertEqual(len(machine.states), len(residuals))
                machines.append((source, language))
        pairs = 0
        for (left, lbits), (right, rbits) in combinations_with_replacement(machines, 2):
            difference = next((w for w, l, r in zip(corpus, lbits, rbits) if l != r), None)
            result = compare(left, right)
            self.assertEqual(result['equivalent'], difference is None)
            self.assertEqual(result['witness'], None if difference is None else list(difference))
            pairs += 1
        self.assertEqual((len(machines), pairs), (324, 52650))

    def test_empty_word_and_union(self):
        raw = {'states': ['null'], 'alphabet': [], 'start': 'null', 'accept': [], 'transitions': {}}
        empty = DFA(raw)
        self.assertEqual(len(minimize(empty)['machine']['states']), 1)
        nullable = DFA(dict(raw, accept=['null']))
        self.assertEqual(compare(empty, nullable)['witness'], [])
        loop = DFA(dict(raw, accept=['null'], alphabet=['open gate'], transitions={'null': {'open gate':'null'}}))
        result = compare(nullable, loop)
        self.assertEqual(result['witness'], ['open gate'])
        self.assertEqual(result['left']['states'], ['null', None])

    def test_number_semantics(self):
        reference = re.compile(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[Ee][+-]?[0-9]+)?')
        machine = read_machine(BASE/'examples/json-number.json')
        for word in words('0.1-e+', 5):
            self.assertEqual(machine.replay(word)['accepted'], bool(reference.fullmatch(''.join(word))))
        report = minimize(machine)
        self.assertEqual(report['unreachable'], ['retired'])
        self.assertEqual(report['origin_map']['exp-upper'], report['origin_map']['exp-lower'])
        self.assertEqual(report['machine'], minimize(DFA(report['machine']))['machine'])
        self.assertTrue(compare(machine, DFA(report['machine']))['equivalent'])

    def test_report_reopen_and_ambiguous_input(self):
        machine = {'alphabet': [], 'states': ['s'], 'start': 's', 'accept': ['s'], 'transitions': {}}
        with TemporaryDirectory() as temp:
            path = Path(temp) / 'machine.json'
            command = [sys.executable, '-B', str(BASE/'finiteglass.py'), 'run', str(path), '[]']
            valid = minimize(DFA(machine))
            path.write_text(json.dumps(valid))
            reopened = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(reopened.returncode, 0)
            self.assertTrue(json.loads(reopened.stdout)['accepted'])
            for mixed in [dict(machine, machine=dict(machine, accept=[])), {'machine': machine},
                          dict(valid, start='s'), dict(valid, origin_map={'s':'unknown'})]:
                path.write_text(json.dumps(mixed))
                bad = subprocess.run(command, capture_output=True, text=True)
                self.assertEqual(bad.returncode, 2)
                self.assertEqual(bad.stdout, '')
                self.assertIn('report', bad.stderr)

    def test_splitter_against_full_table(self):
        generator = random.Random(17016)
        for _ in range(180):
            states = list(map(str, range(generator.randint(3, 60))))
            alphabet = list('abcd')[:generator.randrange(5)]
            edges = {q: {a: generator.choice(states) for a in alphabet if generator.random() < .8}
                     for q in states}
            machine = DFA({'states': states, 'start': '0', 'alphabet': alphabet, 'transitions': edges,
                           'accept': [q for q in states if generator.randrange(3) == 0]})
            reached = reachable(machine)
            self.assertEqual(blocks(signatures(machine, reached)), blocks(partition(machine, reached)))
        machine = chain(5000)
        result = minimize(machine)
        self.assertEqual(len(result['machine']['states']), 5001)
        self.assertTrue(compare(machine, DFA(result['machine']))['equivalent'])

    def test_errors(self):
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            json.loads('{"q":1,"q":2}', object_pairs_hook=unique_object)
        for field, value in [('start', []), ('accept', ['absent']), ('states', ['s','s']),
                             ('transitions', {'s': {'x': 's'}})]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                DFA({'states':['s'], 'start':'s', 'alphabet':[], 'accept':[], 'transitions':{}, field:value})
