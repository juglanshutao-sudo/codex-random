"""Direct, bounded enumeration of every feasible payment amount for tiny groups."""
from collections import defaultdict
from functools import lru_cache
from itertools import combinations_with_replacement
from pathlib import Path
import unittest

from audit import check, check_plan
from ledger import read_json, tally
from plans import make_plan

@lru_cache(maxsize=None)
def oracle(debts, credits):
    if not debts:
        return 0
    # One particular debtor must eventually pay. Cash flows between opening
    # debtors and creditors commute, so try all amounts and recipients for it.
    best = len(debts) + len(credits)
    for index, due in enumerate(credits):
        for n in range(1, min(debts[0],due)+1):
            d = (debts[0]-n, *debts[1:])
            c = (*credits[:index], due-n, *credits[index+1:])
            best = min(best, 1 + oracle(tuple(sorted(filter(None,d))),tuple(sorted(filter(None,c)))))
    return best

def balanced_profiles():
    by_total = defaultdict(list)
    for n in range(1,4):
        for group in combinations_with_replacement(range(1,6),n):
            by_total[sum(group)].append(group)
    for groups in by_total.values():
        for d in groups:
            for c in groups:
                yield d,c

def balances(debt,credit):
    return {**{f"d{i}":-v for i,v in enumerate(debt)}, **{f"c{i}":v for i,v in enumerate(credit)}}

class PlanTests(unittest.TestCase):
    def test_counterexample(self):
        doc,sha = read_json(Path(__file__).resolve().parents[1]/"examples/ten-cents.json")
        for mode,n in (("greedy",4),("auto",3),("exact",3)):
            r = tally(doc,sha,mode)
            self.assertEqual(len(r["transfers"]),n)
            check(doc,sha,r)
        self.assertEqual(tally(doc,sha),tally(doc,sha,"auto"))
        r["plan"]["lower_bound"] = 4
        with self.assertRaises(ValueError):
            check(doc,sha,r)

    def test_all_small_profiles(self):
        for d,c in balanced_profiles():
            amounts = balances(d,c)
            plan,info = make_plan(amounts,"auto")
            self.assertEqual(len(plan),oracle(d,c),(d,c,plan))
            self.assertEqual((plan,info),make_plan(dict(reversed(amounts.items())),"auto"))
            check_plan(amounts,info,len(plan))
            for move in plan:
                amounts[move["from"]] += move["amount"]
                amounts[move["to"]] -= move["amount"]
            self.assertFalse(any(amounts.values()))

    def test_limit_and_large_shortcut(self):
        d = [4,3,3] + [100] * 6
        c = [6,4] + [100] * 6
        amounts = balances(d,c)
        moves,info = make_plan(amounts,"auto")
        self.assertEqual((len(moves),info["proof"]),(10,"none"))
        check_plan(amounts,info,len(moves))
        with self.assertRaises(ValueError):
            make_plan(amounts,"exact")
        amounts = balances([14,3,3]+[100]*6,[14,6]+[100]*6)
        moves,info = make_plan(amounts,"auto")
        self.assertEqual(info["proof"],"participant-bound")
        check_plan(amounts,info,len(moves))

    def test_report_with_unproved_or_false_minimum(self):
        vals = balances((4,3,3),(6,4))
        _,info = make_plan(vals,"greedy")
        with self.assertRaises(ValueError):
            check_plan(vals,{**info,"requested":"auto"},4)
        vals = balances((2,2),(1,3))
        moves,info = make_plan(vals,"exact")
        self.assertEqual((len(moves),info["proof"]),(3,"zero-sum-partition"))
        with self.assertRaises(ValueError):
            check_plan(vals,{**info,"lower_bound":2},3)
