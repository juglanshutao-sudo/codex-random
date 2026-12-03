import itertools
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from kin import ATLAS, Family, tree
from tools.oracle import OPTIONS, evaluate, tables
from tools.paper import build

# Contains a wasted query, exhausted budget, reset, rejected meanings and delivery.
MOVES = ["x", "3", "3", "a", "1", "2", "r", "?", "2", "a", "b", "0", "4", "1",
         "1", "3", "b", "a", "未央", "溪照", "2", "1", "a", "b", "淡桥", "迁灯"]


def terminal(moves):
    return subprocess.run([sys.executable,"-B",str(ROOT/"play.py")],
                          input="\n".join(moves)+"\n",encoding="utf-8",
                          capture_output=True,check=True,timeout=8).stdout


class Tests(unittest.TestCase):
    def test_all_graph_pairs_agree_with_independent_models(self):
        for rows in [ATLAS["training"]]+[c["family"] for c in ATLAS["chapters"]]:
            engine=Family(rows)
            independent=tables(rows)
            self.assertEqual(len(tree(rows)), len(rows))
            for rule in itertools.chain.from_iterable(OPTIONS):
                for src,dst in itertools.product(engine.parent,repeat=2):
                    with self.subTest(rule=rule,src=src,dst=dst):
                        self.assertEqual(engine.word(src,dst,rule),independent[rule].get((src,dst)))

    def test_evidence_budget_and_unique_recipient(self):
        cases=evaluate()
        self.assertEqual(len(cases),3)
        for case in cases:
            self.assertEqual(case["single_random"],"1/3")
            self.assertEqual(case["two_random"],"2/3")
            self.assertEqual(len(case["removed_critical_card"]),2)
            self.assertEqual(len(case["subsets"][0]["recipients"]),2)
            self.assertEqual(case["subsets"][-1]["recipients"],[case["destination"]])
        self.assertEqual(cases,json.loads((ROOT/"evidence/v0-oracle.json").read_text(encoding="utf-8")))

    def test_ambiguity_is_allowed_to_block_guessed_truth(self):
        log=terminal(["b","q"])
        self.assertIn("证据仍有歧义",log)
        self.assertNotIn("已入词簿",log)

    def test_repeat_query_never_bills_again(self):
        log=terminal(["1","1","2","b","q"])
        self.assertEqual(log.count("余票 1"),2)
        self.assertEqual(log.count("回信到埠"),3)
        self.assertNotIn("邮票已用尽",log)
        self.assertIn("已入词簿",log)

    def test_failure_recovery_and_completion(self):
        text=terminal(MOVES)
        for message in ["请输入一个菜单字符","证据仍有歧义","邮票已用尽","重新装入本章",
                        "人名簿里没有","三件旧物均已妥投","封底 ／ 称呼复原簿"]:
            self.assertIn(message,text)
        self.assertEqual(text.count("退印。"),3)
        self.assertEqual(text.count("退回信封。"),3)
        self.assertEqual(text.count("妥投 · "),3)
        self.assertEqual(text.count("家谱路径 "),5)
        self.assertIn("汀乙 → 明洲 → 絮平 → 迁灯",text)
        self.assertIn("aru·var",text)

    def test_paper_in_sync_and_all_letters_present(self):
        page=(ROOT/"editions/letters.html").read_text(encoding="utf-8")
        self.assertEqual(page,build())
        self.assertEqual(page.count('<section class="sheet">'),9)
        self.assertEqual(page.count("<details>"),9)
        for chapter in ATLAS["chapters"]:
            for kind in ("letters","queries","fragments"):
                for card in chapter[kind]:
                    self.assertIn(card[-1],page)


if __name__=="__main__":
    unittest.main()
