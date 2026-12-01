import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from lacuna import decide, evaluate, gaps, propose, review
from model import Restorer, fit

ROOT = Path(__file__).resolve().parent


class RestorationTests(unittest.TestCase):
    def test_two_sides_change_winner(self):
        m = Restorer(fit("点灯守塔\n点灯守塔\n点灯守塔\n点火烧茶"))
        self.assertEqual(m.rank("点", "守塔", 1)[0]["text"], "灯")
        self.assertEqual(m.rank("点", "烧茶", 1)[0]["text"], "火")
        self.assertEqual(m.rank("点", "烧茶", 1, True)[0]["text"], "灯")

    def test_trained_models_differ_and_probabilities_sum(self):
        a = Restorer(fit("aa!\naba\n"))
        b = Restorer(fit("zoo\nzzz\n"))
        self.assertNotEqual(a.rank("", "", 1)[0]["text"], b.rank("", "", 1)[0]["text"])
        for ctx in ("abc", "a", "aa", "z"):
            self.assertAlmostEqual(sum(a.forward.probability(c, ctx) for c in a.alphabet), 1.0)

    def test_width_and_multicodepoint(self):
        m = Restorer(fit("abc cab\n赤白灯🛶\nabc cab\n"))
        for length in range(1, 9):
            ranked = m.rank("a", "b", length)
            self.assertEqual(len(ranked), len({r["text"] for r in ranked}))
            self.assertEqual(ranked[0]["delta_log"], 0)
            self.assertTrue(all(len(r["text"]) == length for r in ranked))
            self.assertEqual(ranked, m.rank("a", "b", length))
        self.assertRaises(ValueError, m.rank, "", "", 9)
        self.assertEqual(decide("=🛶", {"length": 1}), ("manual", "🛶"))
        self.assertRaises(ValueError, decide, "=e\u0301", {"length": 1})

    def test_context_boundaries(self):
        text = "前页\r\n甲[[2]][[1]]丙\n末页"
        a, b = list(gaps(text))
        self.assertEqual((a["left"], a["right"], b["left"], b["right"]), ("甲", "", "", "丙"))
        for invalid in ("普通文本", "[[9]]", "[[1]]和[[oops]]"):
            with self.assertRaises(ValueError):
                list(gaps(invalid))

    def test_human_edit_replay_line_endings_and_tamper(self):
        sample = "[[1]]\r\n甲[[2]]丁\r\n[[1]]"
        session = propose(json.dumps(fit("甲乙丙丁\n甲丙乙丁")), sample)
        expected = session["gaps"][0]["candidates"][1]["text"] + "\r\n甲夜灯丁\r\n[[1]]"
        with patch("builtins.input", side_effect=["2", "=夜灯", "?"]), redirect_stdout(io.StringIO()):
            actual, record = review(session)
        self.assertEqual(actual, expected)
        self.assertEqual((actual, record), review(session, ["2", "=夜灯", "?"]))
        self.assertEqual([d["action"] for d in record["decisions"]], ["candidate", "manual", "unresolved"])
        self.assertRaises(ValueError, review, session, ["6", "=夜灯", "?"])
        session["manuscript"] += "x"
        self.assertRaises(ValueError, review, session, ["2", "=夜灯", "?"])

    def test_heldout_overlap_and_unseen(self):
        model = fit("abb\naab")
        self.assertRaises(ValueError, evaluate, model, "a⟦b⟧b")
        self.assertRaises(ValueError, evaluate, model, "z⟦z⟧\nz⟦z⟧")
        result = evaluate(model, "a⟦z⟧b")
        self.assertTrue(result["cases"][0]["unseen_char"])
        self.assertEqual(result["summary"]["two_sided"]["top5"], 0)

    def test_public_cli_exports_and_prevents_clobber(self):
        def cli(*args):
            return subprocess.run([sys.executable, "-B", str(ROOT / "lacuna.py"), *map(str, args)],
                                  capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            model, packet = tmp / "m", tmp / "s"
            out, evaluation = tmp / "edition", tmp / "eval"
            for args in [("train", ROOT / "demo/training.txt", model),
                         ("suggest", model, ROOT / "demo/manuscript.txt", packet),
                         ("edit", packet, out, "--answers", ROOT / "demo/answers.txt"),
                         ("evaluate", model, ROOT / "demo/heldout.txt", evaluation)]:
                proc = cli(*args)
                self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("青旗缓行", (out / "corrected.txt").read_text())
            self.assertEqual(len(json.loads(evaluation.read_text())["cases"]), 16)
            self.assertNotEqual(cli("edit", packet, out).returncode, 0)
            self.assertNotEqual(cli("train", ROOT / "demo/heldout.txt", model).returncode, 0)
            self.assertEqual(model.read_bytes(), (ROOT / "evidence/model.json").read_bytes())


if __name__ == "__main__":
    unittest.main()
