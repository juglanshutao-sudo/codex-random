"""Independent ordered-roll enumeration and information-boundary tests for live advice."""
from itertools import product
import json
import unittest

from endgame import forecast, revealed
from wick import BASE


def enumerate_ordered(shop, position, stock, sold, number, observed, goal):
    """Paper bookkeeping; expand all 36 tuples rather than symmetry-weighted rolls."""
    def candidates(position, stock, sold, number, pair):
        for step,other in sorted(set([pair,tuple(reversed(pair))])):
            line=position+step
            supply=stock+other
            options=[('-',0)]
            for code,_,low,high,cost,_ in shop['orders']:
                if code not in sold and low<=line<=high and cost<=supply:
                    options.append((code,cost))
            for ticket,cost in options:
                next_sold=sold|{ticket} if ticket!='-' else sold
                yield (step,ticket),(line,max(0,supply-cost-shop['loss'][number-1]),next_sold)

    def solve(position,stock,sold,number):
        if number==7:
            net=sum(price if code in sold else -2 for code,_,_,_,_,price in shop['orders'])
            return net,int(net>=shop['target'])
        coins=wins=0
        for pair in product(range(1,7),repeat=2):
            finals=[solve(*child,number+1) for _,child in candidates(position,stock,sold,number,pair)]
            best=max(finals,key=(lambda x:x) if goal=='coins' else (lambda x:x[::-1]))
            coins+=best[0]
            wins+=best[1]
        return coins,wins
    return {action:solve(*child,number+1) for action,child in candidates(position,stock,sold,number,observed)}


class EndgameChecks(unittest.TestCase):
    def setUp(self):
        self.record=json.loads((BASE/'examples/loft-return.json').read_text())

    def test_all_night_four_actions_and_objectives_against_ordered_oracle(self):
        shop,state,night,pair=revealed(self.record,4)
        for goal in ('coins','lease'):
            expected=enumerate_ordered(shop,7,2,frozenset('AB'),4,(1,3),goal)
            actual=forecast(shop,state,night,pair,goal)
            self.assertEqual({(m.step,m.order):(o.coins,o.renewals) for m,o in actual},expected)
            self.assertTrue(all(o.cases==1296 for _,o in actual))

    def test_teaching_grid_and_midnight_information_boundary(self):
        full=revealed(self.record,5)
        truncated={'shop':'theatre','choices':self.record['choices'][:4],'dice':self.record['dice'][:5]}
        self.assertEqual(full,revealed(truncated,5))
        shop,state,night,pair=full
        options={(m.step,m.order):(o.coins,o.renewals,o.cases)
                 for m,o in forecast(shop,state,night,pair)}
        self.assertEqual(options[(1,'-')],(540,36,36))
        self.assertEqual(options[(1,'C')],(675,27,36))

    def test_last_night_and_bounds(self):
        shop,state,night,pair=revealed(self.record,6)
        for _,out in forecast(shop,state,night,pair):
            self.assertEqual(out.cases,1)
            self.assertEqual(out.renewals,int(out.coins>=15))
        with self.assertRaises(ValueError):
            forecast(shop,state,1,pair)


if __name__=='__main__':unittest.main(verbosity=2)
