import json
import random
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from table import ROOT,decode_moves,menu_path
from src.supper import DISHES,NAMES,DIRECTIONS,SearchLimit,load_choices,meals,read_recipe,replay,solve,start,step,won


def fixed_seat_replay(recipe, moves):
    # Independent physical representation: the slots and their portions are carried
    # clockwise around six fixed seats by slicing a list, rather than indexing a heading.
    ring=[[i, *(p or (None,0))] for i,p in enumerate(recipe.initial)]
    bowls=[[] for name in NAMES]
    for turn,(choice,rotate) in enumerate(moves):
        if choice:
            empty=min((slot for slot in ring if slot[2]==0), key=lambda slot:slot[0])
            empty[1:]=recipe.offers[turn][choice-1]
        if rotate:
            ring=ring[-rotate:]+ring[:-rotate]
        for chair in recipe.lights[turn]:
            slot=ring[chair]
            bowls[chair].append(slot[1] or '空')
            if slot[2]:
                slot[2]-=1
                if not slot[2]: slot[1]=None
    return [''.join(x) for x in bowls],next(i for i,slot in enumerate(ring) if slot[0]==0)


class TableTest(unittest.TestCase):
    def setUp(self):
        self.menu=read_recipe(menu_path('ferry'))

    def test_reference_winners(self):
        for key in ('river','ferry'):
            r=read_recipe(menu_path(key)); moves,stats=solve(r)
            result,events=replay(r,moves)
            self.assertTrue(won(result))
            self.assertEqual((meals(events),result.heading),fixed_seat_replay(r,moves))
            self.assertTrue(won(replay(r,decode_moves(ROOT/f'replays/{key}-win.json',r))[0]))

    def test_thousand_games_against_physical_ring(self):
        for seed in range(1000):
            r=self.menu; state=start(r); rng=random.Random(seed); moves=[]; events=[]
            for _ in range(9):
                choice=rng.choice(load_choices(state)); rotation=rng.choice(DIRECTIONS)
                supply=sum(p[1] for p in state.platter if p)
                before=sum(state.counts)
                state,event=step(r,state,choice,rotation)
                served=sum(state.counts)-before
                added=event['loaded'][2] if event['loaded'] else 0
                self.assertEqual(supply+added-served,sum(p[1] for p in state.platter if p))
                moves.append((choice,rotation)); events.append(event)
            self.assertEqual((meals(events),state.heading),fixed_seat_replay(r,moves))

    def test_bad_meal_does_not_move(self):
        state=start(self.menu)
        for move in ((0,0),(4,0),(1,3),(True,0),(1,False)):
            with self.assertRaises(ValueError): step(self.menu,state,*move)
        self.assertEqual(state,start(self.menu))

    def test_full_platter_and_last_serving(self):
        state=replace(start(self.menu),platter=(('豆',1),)*6)
        with self.assertRaises(ValueError): step(self.menu,state,1,0)
        after,event=step(self.menu,state,0,0)
        self.assertIsNone(event['loaded']); self.assertIsNone(after.platter[0]); self.assertIsNone(after.platter[5])
        self.assertEqual(after.platter[1],('豆',1))

    def test_empty_and_well_priority(self):
        r=self.menu; state=replace(start(r),platter=(None,)*6)
        after,event=step(r,state,1,1)
        self.assertEqual(event['loaded'][0],'A')
        self.assertEqual(after.counts,(0,)*6)
        self.assertEqual(after.platter[0],r.offers[0][0])

    def test_fourth_turn_has_no_rescue(self):
        moves=decode_moves(ROOT/'replays/ferry-missed-beans.json',self.menu)
        state,_=replay(self.menu,moves[:4])
        self.assertIsNone(solve(self.menu,state)[0])
        end,events=replay(self.menu,moves)
        self.assertFalse(won(end)); self.assertGreaterEqual(min(end.counts),2)
        self.assertEqual(meals(events)[5],'笋芋藕')
        with self.assertRaises(ValueError): step(self.menu,end,0,0)
        with self.assertRaises(SearchLimit): solve(self.menu,max_nodes=1)

    def test_bad_files(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'bad.json'
            raw=json.loads(menu_path('river').read_text()); raw['lights'][0]=[1,1]
            path.write_text(json.dumps(raw))
            with self.assertRaisesRegex(ValueError,'不同'):read_recipe(path)
            path.write_text('{')
            with self.assertRaises(ValueError):read_recipe(path)
        with self.assertRaisesRegex(ValueError,'指纹'):decode_moves(ROOT/'replays/river-win.json',self.menu)
        for record in ([['1',2]],[[1]],'10',[[1,0]]*10):
            with self.assertRaises(ValueError): replay(self.menu,record)


if __name__=='__main__':
    unittest.main(verbosity=2)
