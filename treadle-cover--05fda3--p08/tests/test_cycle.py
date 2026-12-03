"""Tiny independent enumerator includes every board and entire loop, no DP."""
import csv
from itertools import combinations, product
from pathlib import Path
import tempfile
import unittest

from solve import foot_plan, read_loom, run
from treadle import compile_to
from wif import Draft


def closed_distance(points):
    return sum(sum(abs(x-y) for x,y in zip(points[i-1], point)) for i,point in enumerate(points))


def brute_cycle(shafts, pedals, pairs, picks):
    best = None
    for board in product(range(1 << shafts), repeat=pedals):
        legal = {}
        for left,right in combinations(range(1,pedals+1),2):
            for press_left,press_right in product((0,1),repeat=2):
                both = press_left and press_right
                if both and (left,right) not in pairs:
                    continue
                raised = (board[left-1]*press_left) | (board[right-1]*press_right)
                legal.setdefault(raised,[]).append(((left,right),both))
        for route in product(*(legal.get(target,()) for target in picks)):
            positions = [point for point,_ in route]
            score = sum(both for _,both in route), closed_distance(positions)
            if best is None or score < best:
                best = score
    return best


class Cycles(unittest.TestCase):
    def test_every_board_and_route(self):
        all_pairs = tuple(combinations((1,2,3),2))
        for shafts, pairs, picks in [(2, all_pairs,(1,3,2)), (3,all_pairs,(1,2,4,3)),
                                      (3,((1,3),),(4,3,2,1,6)), (2,((1,2),),(0,1,3,2))]:
            with self.subTest(picks=picks):
                profile = read_loom(dict(mechanism='rising_union',treadles=3,
                                         allowed_pairs=[list(p) for p in pairs]))
                status,best,_ = run(Draft(shafts,tuple(range(1,shafts+1)),picks),profile,512,cyclic=True)
                oracle = brute_cycle(shafts,3,pairs,picks)
                self.assertEqual(status,'infeasible' if oracle is None else 'optimal')
                self.assertEqual(best[0] if best else None,oracle)
                if best:
                    score, board, steps = best
                    self.assertEqual(score[1],closed_distance([step[:2] for step in steps]))
                    for target, (_,_,pressed) in zip(picks,steps,strict=True):
                        expected=0
                        for j in pressed:
                            expected |= board[j-1]
                        self.assertEqual(expected,target)

    def test_single_pick_and_single_pedal(self):
        for t,board,sequence in [(1,(1,),(0,1,0)),(3,(1,2,4),(3,))]:
            loom=read_loom(dict(mechanism='rising_union',treadles=t,allowed_pairs='all'))
            score, _=foot_plan(board,sequence,loom,cyclic=True)
            self.assertEqual(score[1],0)

    def test_endpoints_may_differ(self):
        loom=read_loom(dict(mechanism='rising_union',treadles=3,allowed_pairs='all'))
        (double,cost),steps=foot_plan((1,2,4),(3,6),loom,cyclic=True)
        self.assertEqual((double,cost),(2,4))
        self.assertEqual([step[:2] for step in steps],[(1,2),(2,3)])

    def test_published_case_repeat(self):
        examples = Path(__file__).resolve().parents[1]/'examples'
        with tempfile.TemporaryDirectory() as tmp:
            src,loom=examples/'tim14.wif',examples/'ten.json'
            costs=[]
            for cyclic in (False,True):
                out=Path(tmp)/str(cyclic)
                report=compile_to(src,loom,out,1000,cyclic)
                rows=list(csv.DictReader((out/'score.csv').read_text().splitlines()))
                positions=[(int(row['left_position']),int(row['right_position'])) for row in rows]
                costs.append(closed_distance(positions))
                self.assertEqual(report['verification']['cells'],224)
                if cyclic:
                    self.assertEqual(report['cost']['foot_travel'],costs[-1])
                    self.assertEqual(report['cycle']['return_travel'],sum(abs(a-b) for a,b in zip(positions[0],positions[-1])))
                    self.assertEqual(report['status'],'feasible')
                    self.assertEqual(report['cycle']['selected_board_foot_plan'],'optimal')
            self.assertEqual(costs,[28,26])


if __name__=='__main__':
    unittest.main()
