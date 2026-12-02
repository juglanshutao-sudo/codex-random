"""Check literal item removals without using either program's utility or graph helpers."""
import itertools
import json
from pathlib import Path
import random
import unittest

from allocate import allocate
from model import Instance
from verify import verify

ROOT = Path(__file__).resolve().parents[1]


class Oracle(unittest.TestCase):
    def check_case(self, raw):
        case = Instance.parse(raw)
        cert = allocate(case)
        self.assertEqual(verify(case,cert), len(case.agents)*(len(case.agents)-1))
        allocation = list(cert['allocation'].values())
        self.assertCountEqual([g for bundle in allocation for g in bundle],case.goods)
        for i, row in enumerate(raw['values']):
            values = dict(zip(case.goods,row))
            own = sum(values[g] for g in allocation[i])
            for bundle in allocation:
                self.assertTrue(any(own >= sum(values[g] for g in bundle if g != removed)
                                    for removed in [None,*bundle]))
        return cert

    def test_all_729_two_agent_ternary_matrices(self):
        for values in itertools.product(range(3), repeat=6):
            self.check_case(dict(agents=['A','B'], goods=['x','y','z'],
                                 values=[list(values[:3]),list(values[3:])]))

    def test_200_seeded_cases(self):
        rng = random.Random(1729)
        for _ in range(200):
            agents = [f'A{i}' for i in range(rng.randrange(1,7))]
            goods = [f'g{i}' for i in range(rng.randrange(15))]
            self.check_case(dict(agents=agents, goods=goods,
                                 values=[[rng.randrange(8) for _ in goods] for _ in agents]))

    def test_four_way_exchange_of_whole_bundles(self):
        raw = json.loads((ROOT/'examples'/'expedition.json').read_text())
        cert = self.check_case(raw)
        self.assertIn({'action':'rotate', 'cycle':['Bao','Dee','Cy','Eli']},cert['steps'])
        self.assertEqual(cert['allocation']['Dee'], ['Sextant','Sounder'])
        self.assertEqual(cert['allocation']['Eli'], ['Logbook','Telescope'])
