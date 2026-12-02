import csv
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from wick import BASE, SHOPS, State, ceiling, decode_move, moves, replay, start, total, write_record


def paper_oracle(shop, dice):
    """Enumerate assignments and order letters as paper plans, without move generation."""
    orders=dict((r[0],r[2:]) for r in shop['orders'])
    best=-2*len(orders)
    for assignment in product(*dice):
        for tickets in product(['-',*orders],repeat=len(dice)):
            pulled=[t for t in tickets if t!='-']
            if len(pulled)!=len(set(pulled)):continue
            wax=shop['stock']
            line=income=0
            for night,(step,ticket) in enumerate(zip(assignment,tickets)):
                line+=step
                a,b=dice[night]
                wax+=b if step==a else a
                if ticket!='-':
                    lo,hi,cost,price=orders[ticket]
                    if not lo<=line<=hi or wax<cost:break
                    income+=price
                    wax-=cost
                wax=max(0,wax-shop['loss'][night])
            else:
                best=max(best,income-2*(len(orders)-len(pulled)))
    return best


class Verify(unittest.TestCase):
    def test_three_night_oracle_against_dp(self):
        for shop in SHOPS.values():
            for dice in [[(2,5),(3,3),(6,1)],[(1,1),(1,1),(1,1)],[(6,6),(1,6),(2,4)]]:
                with self.subTest(shop=shop['title'],dice=dice):
                    self.assertEqual(paper_oracle(shop,dice),ceiling(shop,dice))

    def test_paper_register_matches_replay(self):
        with (BASE/'evidence/paper-register.csv').open() as f:
            table=list(csv.DictReader(f))
        self.assertEqual(len(table),18)
        for key,expected_net in [('ferry',31),('theatre',17),('archive',22)]:
            record=json.loads((BASE/'examples'/f'{key}-play.json').read_text())
            shop,trace=replay(record)
            for i,(r,m) in enumerate(zip([r for r in table if r['shop']==key],trace)):
                self.assertEqual([int(r['die1']),int(r['die2'])],record['dice'][i])
                fields='night step wick available order spent melted wax'.split()
                observed=[i+1,m.step,m.state.wick,m.before,m.order,m.spent,m.melted,m.state.wax]
                self.assertEqual([r[k] for k in fields],list(map(str,observed)))
            self.assertEqual(total(shop,trace[-1].state)[2],expected_net)

    def test_endpoints_skip_and_single_delivery(self):
        shop=SHOPS['ferry']
        def legal(wick,step,sold=''):
            return [m.order for m in moves(shop,State(wick,20,sold),0,[step,step])]
        for step in [2,5]:self.assertIn('A',legal(0,step))
        self.assertNotIn('A',legal(0,6))
        self.assertNotIn('A',legal(0,2,'A'))
        self.assertEqual(len(legal(0,2)),len(set(legal(0,2))))

    def test_no_negative_stock_and_late_orders_charged(self):
        m=decode_move(SHOPS['archive'],State(4,1),1,[1,2],[2,'A'])
        self.assertEqual((m.before,m.spent,m.melted,m.state.wax),(2,2,0,0))
        self.assertEqual(total(SHOPS['archive'],start(SHOPS['archive'])),(0,12,-12))

    def test_illegal_record_and_preserve_inputs(self):
        record=json.loads((BASE/'examples/ferry-play.json').read_text())
        with TemporaryDirectory() as d:
            path=Path(d)/'saved.json'
            write_record(path,record)
            with self.assertRaises(FileExistsError):write_record(path,{})
            self.assertEqual(json.loads(path.read_text()),record)
        for broken in [dict(record,choices=[]),dict(record,dice=[[True,4]]*6),
                       dict(record,choices=[[5,'F']]*6),dict(record,dice=[[7,2]]*6)]:
            with self.assertRaises(ValueError):replay(broken)


if __name__=='__main__':unittest.main(verbosity=2)
