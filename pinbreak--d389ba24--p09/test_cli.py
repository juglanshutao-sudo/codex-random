import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from engine import value

ENTRY = Path(__file__).with_name("pinbreak.py")


def run(*args, keys=""):
    return subprocess.run([sys.executable, str(ENTRY), *map(str,args)],
                          input=keys, capture_output=True, text=True)


class CliTests(unittest.TestCase):
    def test_resume_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'game.json'
            first = run('play','--board','XXX.XX','--opponent','local','--save',path,keys='4 1\n1 1\nquit\n')
            self.assertEqual(first.returncode, 0)
            self.assertIn('请给出合法', first.stdout)
            self.assertEqual(json.loads(path.read_text())['moves'], [[1,1]])
            self.assertIn('先手获胜', run('resume',path,keys='2 2\n5 2\n').stdout)
            self.assertIn('终局，先手获胜', run('replay',path).stdout)
            bad=json.loads(path.read_text())
            bad['moves'].append([1,1])
            path.write_text(json.dumps(bad))
            self.assertEqual(run('replay',path).returncode,2)

    def test_master_as_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'ai.json'
            r=run('play','--seat','second','--board','XXX.XX','--save',path)
            self.assertEqual(r.returncode,0)
            self.assertIn(json.loads(path.read_text())['moves'][0], [[1,1],[3,1]])

    def test_width_bound(self):
        self.assertEqual(run('solve','X'*256).returncode,0)
        self.assertEqual(run('solve','X'*257).returncode,2)

    def test_empty_game_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"empty.json"
            result = run("play","--board","...", "--save",path)
            self.assertEqual(result.returncode,0)
            self.assertEqual(json.loads(path.read_text())["moves"], [])
            for command in ("resume","replay"):
                self.assertIn("后手获胜",run(command,path).stdout)
