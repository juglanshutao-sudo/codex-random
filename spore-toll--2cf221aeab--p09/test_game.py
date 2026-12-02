import json
from pathlib import Path
import unittest

from spore import Board, generate


def reference(b, own, rival, energy):
    """Slow recursive oracle with sets and coordinate distances."""
    if all(i in own for i,c in enumerate(b.cells) if c=='F'):
        return 0
    if any(b.cells[i]=='F' for i in rival):
        return None

    def fringe(colony, blocked):
        return {i for i,c in enumerate(b.cells) if i not in blocked and c!='#' and
                any(abs(i%b.width-j%b.width)+abs(i//b.width-j//b.width)==1 for j in colony)}
    wins=[]
    for i in fringe(own,own|rival):
        paid=energy-(2 if b.cells[i]=='~' else 1)
        if paid<0:
            continue
        new=own|{i}
        if all(j in new for j,c in enumerate(b.cells) if c=='F'):
            wins.append(1)
            continue
        opts=fringe(rival,new|rival)
        other=rival|{min(opts,key=b.order.index)} if opts else rival
        depth=reference(b,new,other,paid+(3 if b.cells[i]=='+' else 0))
        if depth is not None:
            wins.append(1+depth)
    return min(wins,default=None)


class Rules(unittest.TestCase):
    def test_oracle(self):
        for path in sorted(Path('campaign').glob('*.json')):
            b=Board(json.loads(path.read_text()))
            shortest=reference(b,{b.cells.index('P')},{b.cells.index('R')},b.start.enzyme)
            self.assertEqual(len(b.solve()),shortest)

    def test_priority_order_is_a_permutation(self):
        d=dict(generate(2,2).data)
        d['priority']=d['priority'][:-1]
        with self.assertRaisesRegex(ValueError,'priority'):
            Board(d)

    def test_immediate_victory_preempts_reply(self):
        b=Board(dict(title='Test',width=3,cells='PFR##....',priority=[1,5,6,7,8],enzyme=1))
        self.assertEqual(b.replay([1]),dict(turns=[dict(move='B1',rival=None,enzyme=0)],won=True,legal=[]))
        with self.assertRaises(ValueError):
            b.replay([1,5])

    def test_starvation(self):
        b=Board(dict(title='Test',width=3,cells='P~F###R..',priority=[1,2,7,8],enzyme=1))
        self.assertIsNone(b.solve())

    def test_rival_pass(self):
        b=Board(dict(title='Test',width=3,cells='P.F###R##',priority=[1,2],enzyme=2))
        self.assertIsNone(b.replay([1])['turns'][0]['rival'])

    def test_losing_opening(self):
        b=generate(0,2)
        self.assertFalse(b.opening_report()['A3'])

if __name__=='__main__':
    unittest.main()
