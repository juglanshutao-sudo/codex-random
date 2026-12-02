import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from table import position_view


class BoardInterchange(unittest.TestCase):
    def test_replay_and_fork_finished_game(self):
        record = json.loads(Path("evidence/match.json").read_text())
        state = position_view(record)
        self.assertTrue(state["ended"])
        self.assertEqual((state["board"][6], state["board"][13]), (22, 26))
        self.assertEqual(len(state["sides"]), len(record["moves"]))
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "finished.json"
            subprocess.run([sys.executable, "court.py", "play", "--resume",
                            "evidence/match.json", "--out", str(copy)], check=True,
                           capture_output=True)
            self.assertEqual(json.loads(copy.read_text()), record)

    def test_bonus_and_invalid_import(self):
        record = {"format":"seed-court/kalah-six-v1","seeds":4,"moves":[3],"analyse":True}
        state = position_view(record)
        self.assertEqual(state["seat"], 0)
        self.assertIn(state["choice"], state["legal"])
        with self.assertRaises(ValueError):
            position_view({**record, "moves":[3,3]})
