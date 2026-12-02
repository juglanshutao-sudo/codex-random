import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from exchange import END, Shift, comparison, policy


class DebriefTest(unittest.TestCase):
    def test_route_reasons_match_options(self):
        game = Shift("snow", 17)
        observed = set()
        while game.clock < END:
            text = game.board()
            for call in game.calls.values():
                if not game.available(call):
                    continue
                for line, minutes in call.routes:
                    reason = game.obstruction(call, line, minutes)
                    self.assertEqual(bool(reason), (call.code, line) not in game.choices())
                    self.assertIn(reason or f"占线 {minutes} 分钟", text)
                    for word in ("占用至", "检修冲突", "已过期限"):
                        if word in reason:
                            observed.add(word)
            game.step(policy(game, "relay"))
        self.assertEqual(observed, {"占用至", "检修冲突", "已过期限"})

    def test_changed_route_exact_replay(self):
        game = Shift("snow", 17)
        while game.clock < END:
            game.step(policy(game, "deadline"))
        before = (game.actions.copy(), game.journal.copy())
        report = comparison(game, 0, "1/A")
        self.assertIn("总分 22 → 20", report)
        self.assertIn("失去送达：2 家书回音", report)
        self.assertIn("被迫等待：:01 1/C", report)
        self.assertEqual((game.actions, game.journal), before)
        observed = report.split("对照交班簿\n", 1)[1]
        commands = "1/A wait 3/B 4/A 5/B 6/C 7/B wait 8/B 9/C wait wait".split()
        result = subprocess.run([sys.executable, "-B", "exchange.py", "--story", "snow", "--seed", "17"],
                                input="\n".join([*commands, "quit"])+"\n", text=True, capture_output=True, check=True)
        self.assertIn("交班簿\n"+observed+"\n", result.stdout)
        with self.assertRaises(ValueError):
            comparison(game, 0, "8/A")

    def test_cli_completion_and_readback(self):
        game = Shift("snow", 17)
        while game.clock < END:
            game.step(policy(game, "deadline"))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"夜班存档.json"
            cmd = [sys.executable, "-B", "exchange.py"]
            result = subprocess.run(cmd+["--story", "snow", "--seed", "17"],
                                    input="\n".join(game.actions+[f'save "{path}"', "quit"])+"\n",
                                    text=True, capture_output=True, check=True)
            self.assertIn("已存档", result.stdout)
            loaded = subprocess.run(cmd+["--load", str(path), "--compare", "0", "1/A"],
                                    text=True,capture_output=True,check=True)
            self.assertIn(comparison(game, 0, "1/A"), loaded.stdout)
