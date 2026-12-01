from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


def run(*args, turns=""):
    return subprocess.run([sys.executable,"-B",str(ROOT/"play.py"),*args],input=turns,
                          capture_output=True,text=True,cwd=ROOT)


class Sitting(unittest.TestCase):
    def test_human_plays_each_side_and_replays(self):
        with tempfile.TemporaryDirectory() as d:
            path=str(Path(d)/"ballot.json")
            circle=run("play","--lesson","contact","--side","circle","--save",path,turns="W9\nL1\n")
            self.assertEqual(circle.returncode,0,circle.stderr)
            self.assertIn("illegal fold",circle.stdout)
            self.assertIn("Circle wins",circle.stdout)
            self.assertIn("Circle wins",run("replay",path).stdout)
            square=run("play","--lesson","minority","--side","square",turns="L2\nR1\nL1\n")
            self.assertEqual(square.returncode,0,square.stderr)
            self.assertIn("Square wins",square.stdout)
            self.assertIn("Computer",square.stdout)

    def test_score_draw_singleton_invalid_exit(self):
        for cards,expected in [(["..",".."],"Draw"),(["XX","X."],"Square wins"),(["OX"],"Draw")]:
            moves=["--moves","R1"] if len(cards)>1 else []
            result=run("line","--cards",*cards,*moves)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn(expected,result.stdout)
        bad=run("line","--lesson","contact","--moves","L1","L1")
        self.assertEqual(bad.returncode,2)
        self.assertIn("illegal fold",bad.stderr)

    def test_default_play_resume_and_seed_agree(self):
        with tempfile.TemporaryDirectory() as d:
            path=str(Path(d)/"saved.json")
            first=run("play","--seed","0","--width","6","--side","both","--save",path,turns="R2\nq\n")
            self.assertEqual(first.returncode,0,first.stderr)
            resumed=run("play","--load",path,"--side","watch")
            self.assertEqual(resumed.returncode,0,resumed.stderr)
            direct=run("line","--seed","0","--width","6","--moves","R2","--finish")
            self.assertEqual(direct.stdout.splitlines()[-1],resumed.stdout.splitlines()[-1])
            self.assertIn("Independent layer recount",direct.stdout)
