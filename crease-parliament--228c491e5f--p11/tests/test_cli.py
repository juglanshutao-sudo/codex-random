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

    def test_tracks_moving_layers_and_inspects_current_stack(self):
        sit=run("play","--cards","XO","O.","O.","XO","--side","both",
                turns="L1\nL1\n查看 1\n堆 0\n提示\n规则\n退出\n")
        self.assertEqual(sit.returncode,0,sit.stderr)
        for phrase in ("#1B #2F  ->  #2B #1F", "现列 1", "顶层 → 底层",
                       "第 1 层", "第 3 层", "列号范围 1–2", "终局圆减方",
                       "圆印先折", "Sitting paused"):
            self.assertIn(phrase,sit.stdout)

    def test_12_column_board_uses_two_labelled_panels(self):
        sit=run("line","--seed","27","--width","12")
        self.assertEqual(sit.returncode,0,sit.stderr)
        self.assertIn("columns 1–6",sit.stdout)
        self.assertIn("columns 7–12",sit.stdout)
        self.assertIn("#12F",sit.stdout)

    def test_coach_reconstructs_two_checked_branches(self):
        import shlex
        args=("replay","examples/03-lost-majority.json")
        plain=run(*args)
        self.assertNotIn("First loss",plain.stdout)
        reply=run(*args,"--coach")
        self.assertEqual(reply.returncode,0,reply.stderr)
        for term in ("First loss / 首次让分", "第 1 折", "R3", "+1 → -1", "损失 2",
                     "R2 L3 L4 R4", "实走分支", "替代分支"):
            self.assertIn(term,reply.stdout)
        lines=[line.split("$ ",1)[1] for line in reply.stdout.splitlines() if line.startswith("$ ")]
        self.assertEqual(len(lines),2)
        for line,result in zip(lines,("Square wins","Circle wins")):
            command=shlex.split(line)
            replay=run(*command[2:])
            self.assertEqual(replay.returncode,0,replay.stderr)
            self.assertIn(result,replay.stdout)
            self.assertIn("7 sealed seams",replay.stdout)

    def test_coach_square_minimises_and_detects_same_winner_loss(self):
        with tempfile.TemporaryDirectory() as d:
            path=str(Path(d)/"roll.json")
            self.assertEqual(run("line","--seed","0","--moves","L2","L2","--save",path).returncode,0)
            reply=run("replay",path,"--coach")
            self.assertEqual(reply.returncode,0,reply.stderr)
            for term in ("第 2 折", "Square 方印", "+1 → +2", "损失 1", "Open sitting"):
                self.assertIn(term,reply.stdout)

    def test_coach_handles_no_actions_and_tied_optimal(self):
        with tempfile.TemporaryDirectory() as d:
            path=str(Path(d)/"roll.json")
            for args in (("--cards","OX"),("--lesson","swing","--moves","L3")):
                self.assertEqual(run("line",*args,"--save",path).returncode,0)
                reply=run("replay",path,"--coach")
                self.assertEqual(reply.returncode,0,reply.stderr)
                self.assertIn("已走折法均保持最优票差",reply.stdout)
                self.assertNotIn("替代分支",reply.stdout)
