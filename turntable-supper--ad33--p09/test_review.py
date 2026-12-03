"""Prove forks at both ends of a supper, recheck witnesses and exercise the public CLI."""
import json
import os
import subprocess
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from src.rewind import review
from src.supper import last_lights, read_recipe, replay, won
from table import ROOT,decode_moves,menu_path
from test_game import fixed_seat_replay

EVIDENCE=ROOT/'evidence/revision'
BLIND=EVIDENCE/'blind-supper.json'


def run(*args,folder,input=''):
    return subprocess.run([sys.executable,'-B',str(ROOT/'table.py'),*map(str,args)],
                          cwd=folder,input=input,text=True,capture_output=True,timeout=20)


class ReviewTest(unittest.TestCase):
    def setUp(self):
        self.recipe=read_recipe(menu_path('ferry'))
        self.moves=decode_moves(BLIND,self.recipe)

    def test_blind_branch_with_exact_budget(self):
        report=review(self.recipe,self.moves)
        self.assertEqual((report.outcome,report.keep),('fork',3))
        self.assertEqual(last_lights(self.recipe)[5],6)
        self.assertEqual(report.witness[:3],tuple(map(tuple,self.moves[:3])))
        self.assertEqual(report.witness[3],(3,0))
        self.assertEqual(fixed_seat_replay(self.recipe,report.witness)[0][5],'笋芋豆')
        self.assertEqual(dict((k,(n,w)) for k,n,w in report.checks)[4],(226,False))
        self.assertEqual(review(self.recipe,self.moves,report.nodes),report)
        limited=review(self.recipe,self.moves,report.nodes-1)
        self.assertEqual((limited.outcome,limited.witness,limited.keep),('unknown',None,None))

    def test_other_players_keep_different_prefix(self):
        for key in ('river','ferry'):
            r=read_recipe(menu_path(key))
            moves=decode_moves(EVIDENCE/f'{key}-other.json',r)
            a=review(r,moves)
            self.assertEqual((a.outcome,a.keep),('fork',4))
            self.assertEqual(a.witness[:4],tuple(map(tuple,moves[:4])))
            self.assertNotEqual(a.witness[4],tuple(moves[4]))
            self.assertTrue(won(replay(r,a.witness)[0]))

    def test_first_and_last_action_can_be_the_fork(self):
        r=replace(self.recipe,wishes=('豆',)*6,initial=(('豆',3),('豆',3),None,None,('豆',3),('豆',3)),
                  offers=((('豆',3),)*3,)*9,
                  lights=((0,1),(0,1),(2,3),(2,3),(4,5),(4,5),(2,3),(4,5),(2,4)))
        a=review(r,[(1,-2)])
        self.assertEqual((a.outcome,a.keep),('fork',0))
        self.assertTrue(won(replay(r,a.witness)[0]))
        r=read_recipe(menu_path('river'))
        moves=[(2,0),(3,-2),(2,-2),(3,0),(1,-1),(3,1),(3,1),(1,2),(1,0)]
        a=review(r,moves)
        self.assertEqual((a.outcome,a.keep,a.witness[-1]),('fork',8,(1,1)))
        self.assertTrue(won(replay(r,a.witness)[0]))

    def test_impossible_menu_open_prefix_win_and_invalid_budget(self):
        r=replace(self.recipe,lights=((0,1),)*9)
        self.assertIsNone(last_lights(r)[5])
        a=review(r,[])
        self.assertEqual((a.outcome,a.keep,a.witness),('initial_dead',None,None))
        a=review(self.recipe, self.moves[:2])
        self.assertEqual((a.outcome,a.keep),('open',2))
        self.assertEqual(review(self.recipe,a.witness,1).outcome,'won')
        for budget in (-1,0,True):
            with self.assertRaises(ValueError):review(self.recipe,[],budget)

    def test_process_paper_branch_replay_resume_and_original(self):
        body=''.join(f'{x} {y}\n' for x,y in self.moves)
        with TemporaryDirectory() as tmp:
            before=Path(tmp)/'original.json'; after=Path(tmp)/'saved.json'
            game=run('play','ferry','--save',before,folder=tmp,input=body+'r\n')
            self.assertEqual(game.returncode,0,game.stderr)
            self.assertIn('第 4 回落筷后，全桌已无胜解',game.stdout)
            self.assertIn('末次亮席是第 6 回',game.stdout)
            self.assertEqual(decode_moves(before,self.recipe),self.moves)
            paper=run('review','ferry','--paper','--save-win',after,folder=tmp,input='3 9\n'+body)
            self.assertEqual(paper.returncode,0,paper.stderr)
            self.assertIn('请重录这一行',paper.stdout)
            self.assertEqual(decode_moves(after,self.recipe)[:3],self.moves[:3])
            replayed=run('replay','ferry',after,folder=tmp)
            self.assertIn('全桌达标',replayed.stdout)
            winning=decode_moves(after,self.recipe)
            suffix=''.join(f'{x} {y}\n' for x,y in winning[3:])
            rebuilt=run('play','ferry','--after',before,'--through','3',folder=tmp,input=suffix)
            self.assertEqual(rebuilt.returncode,0)
            self.assertIn('已用餐 3/9 回',rebuilt.stdout)
            self.assertIn('全桌达标',rebuilt.stdout)
            self.assertEqual(decode_moves(before,self.recipe),self.moves)
            self.assertIn('原局已经全桌达标',run('review','ferry',after,folder=tmp).stdout)
            self.assertEqual(run('play','ferry','--after',before,'--through','10',folder=tmp).returncode,2)
            self.assertEqual(run('review','ferry','--paper',folder=tmp,input='1 0\n').returncode,2)

    def test_unknown_and_conflicting_output_preserve_sources(self):
        with TemporaryDirectory() as tmp:
            original=Path(tmp)/'source.json'; original.write_bytes(BLIND.read_bytes())
            hard=Path(tmp)/'alias'; os.link(original,hard)
            for alias in (original,hard):
                self.assertEqual(run('review','ferry',original,'--save-win',alias,folder=tmp).returncode,2)
                self.assertEqual(run('play','ferry','--after',original,'--through',3,'--save',alias,folder=tmp).returncode,2)
            saved=Path(tmp)/'untouched.json'; saved.write_text('untouched')
            limited=run('review','ferry',original,'--nodes',1,'--save-win',saved,folder=tmp)
            self.assertEqual(limited.returncode,3)
            self.assertIn('仍未知',limited.stdout)
            self.assertNotIn('可救的一手',limited.stdout)
            self.assertEqual(saved.read_text(),'untouched')
            self.assertEqual(original.read_bytes(),BLIND.read_bytes())
            self.assertEqual(run('review','river',original,folder=tmp).returncode,2)
            self.assertEqual(run('review','ferry',original,'--nodes',0,folder=tmp).returncode,2)


if __name__=='__main__':
    unittest.main(verbosity=2)
