import itertools
import json
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.voyages import solve, Invalid
from walker import walk


class Geometry(unittest.TestCase):
    base = json.loads((ROOT/'examples/three-square.json').read_text())

    def test_all_permutation_pairs_to_degree_three(self):
        for n in (1,2,3):
            perms=list(itertools.permutations(range(1,n+1)))
            for h,v in itertools.product(perms,repeat=2):
                for sheet in range(1,n+1):
                    for dx,dy in [(1,0),(0,-1),(2,-1),(-3,2),(-2,-2)]:
                        d=dict(self.base,h=list(h),v=list(v),sheet=sheet,dx=dx,dy=dy)
                        result=solve(d)
                        self.assertEqual(walk(d),[[s['t1'],s['sheet'],s['edge'],*s['to']] for s in result['segments']])
                        for component in result['components']:
                            vertices=[result['vertices'][i-1] for i in component['vertices']]
                            sw_sets={frozenset(int(c.split(':')[0]) for c in vertex['corners'] if c.endswith(':SW')) for vertex in vertices}
                            self.assertEqual(sw_sets,{frozenset(c) for c in component['commutator_cycles']})

    def test_v0_and_two_counterexamples(self):
        for entry in json.loads((ROOT/'evidence/v0.json').read_text()):
            r=solve(entry['input'])
            self.assertEqual(entry['events'][-1][0],r['time'])
        r=solve(dict(self.base,h=[1],v=[1],dx=1,dy=0))
        self.assertEqual((r['time'],r['segments'][0]['t1'],r['segments'][0]['next_sheet']),('1','1/2',1))
        r=solve(dict(self.base,dy=0))
        self.assertEqual((r['orbit'],r['time'],r['base_period']),([1,2],'2','1'))

    def test_corner_all_quadrants_regular_and_singular(self):
        for dx,dy,corner in [(1,1,'NE'),(-1,1,'NW'),(1,-1,'SE'),(-1,-1,'SW')]:
            for h,v,turns in [([1],[1],1),([2,1,3],[3,2,1],3)]:
                r=solve(dict(self.base,h=h,v=v,y='1/2',dx=dx,dy=dy))
                self.assertEqual((r['time'],r['vertex']['corner'],r['vertices'][0]['angle_turns']),('1/2',corner,turns))
                self.assertIsNone(r['unit_permutation'])

    def test_bad_inputs(self):
        bad=[dict(h=[1,1,3]),dict(v=[1]),dict(v=[1,True,3]),dict(x='1/0'),dict(x='3/3'),
             dict(y='0'),dict(y='1.25'),dict(y=0.25),dict(dx=0,dy=0),dict(dx=33),
             dict(sheet=0),dict(sheet=1.0),dict(x='1/1000000000'),dict(extra=True)]
        for delta in bad:
            with self.subTest(delta=delta), self.assertRaises(Invalid):
                solve(dict(self.base,**delta))

    def test_maxima_and_close_events(self):
        for dx,dy in [(31,32),(32,-32),(-32,31)]:
            d=dict(self.base,h=list(range(2,25))+[1],v=list(range(1,25)),sheet=24,
                   x='499999999/999999999',y='500000000/999999999',dx=dx,dy=dy)
            self.assertEqual(walk(d), [[s['t1'],s['sheet'],s['edge'],*s['to']] for s in solve(d)['segments']])

if __name__=='__main__':
    unittest.main(verbosity=2)
