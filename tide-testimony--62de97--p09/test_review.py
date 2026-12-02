import itertools
import tempfile
import unittest
from pathlib import Path

from court import Hearing, claim_id, restore, save
from test_court import certificates, valid_in


class ReviewTests(unittest.TestCase):
    def test_closed_gate_and_index(self):
        game = Hearing(11)
        self.assertEqual(game.act("review"), "本案尚未宣判，复核须在举证结束后查阅。")
        index = game.act("index")
        self.assertEqual(index.count("\n"), len(game.case["records"]))
        self.assertNotIn("下一响", index)
        self.assertEqual(game.read, set())
        self.assertEqual(game.log, [])

    def test_minimal_proof_and_each_countermodel(self):
        for seed in (7, 11, 23):
            game = Hearing(seed)
            for stage in range(3):
                case = game.case
                i, chains = next(certificates(case))
                wrong = (i+1) % 8
                game.act(f"ask W{wrong//2+1}")
                game.act("read R1")
                game.act(f"file {claim_id(wrong)} R1")
                self.assertEqual(game.scores[-1], 0)
                review = game.act("review")
                self.assertIn("应撤回 "+claim_id(i), review)
                records = [int(line.split()[0][1:])-1 for line in review.splitlines()
                           if line.startswith("R")]
                self.assertIn(records, chains)
                names = [name for name, _ in case["events"]]
                for line in review.splitlines():
                    if line.startswith("撤去 R"):
                        start, _, order = line.partition("容许：")
                        removed = int(start[4:start.index("，")])-1
                        timeline = tuple(names.index(n) for n in order.split(" → "))
                        self.assertTrue(valid_in(timeline, case["claims"][i]))
                        for r in records:
                            self.assertEqual(valid_in(timeline, case["records"][r]), r != removed)
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp)/"save.json"
                    save(game, path)
                    self.assertEqual(restore(path).act("review"), review)
                game.act("next")
