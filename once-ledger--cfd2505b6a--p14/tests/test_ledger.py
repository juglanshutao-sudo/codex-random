from copy import deepcopy
from pathlib import Path
import itertools
import unittest

from kernel import prove, replay
from search import Search
from syntax import LedgerError, Parser, display

EX = Path(__file__).resolve().parents[1] / "examples"


def parse(text):
    return Parser(text).problem()


def example(name):
    return parse((EX / (name + ".once")).read_text())


class KernelTests(unittest.TestCase):
    def test_handwritten(self):
        for name in ("counter", "package", "closure", "one_use", "unit", "combined", "shared"):
            with self.subTest(name=name):
                p = example(name)
                self.assertEqual(replay(p, prove(p, p.proof))["term"], display(p.proof))

    def test_alternative_tensor_splits(self):
        for left, right in itertools.permutations(["red", "blue"]):
            p = parse(f"linear red:T; linear blue:T; goal T*T; proof (pair {left} {right});")
            tree = prove(p, p.proof)["tree"]
            self.assertEqual([n["linear"] for n in tree["children"]], [[left], [right]])

    def test_double_spends(self):
        for name, expected in (("double", "red"), ("double_function", "permit")):
            with self.subTest(name=name):
                p = example(name)
                with self.assertRaisesRegex(LedgerError, f"重复消费 {expected}.*首次.*再次"):
                    prove(p, p.proof)

    def test_rejects_abandonment_shadow_and_bad_elimination(self):
        bad = [
            ("linear x: A; goal 1; proof unit;", "初始资源未消费 x"),
            ("goal A -o 1; proof (fun x A unit);", "局部资源未消费 x"),
            ("linear x:A; goal A -o A; proof (fun x A x);", "遮蔽 x"),
            ("linear p:A*B; goal A; proof (split p x y x);", "局部资源未消费 y"),
            ("linear p:A*A; goal A; proof (split p x x x);", "重复绑定"),
            ("linear x:A; goal 1; proof (drop1 x unit);", "单位消去"),
            ("linear p:A; goal A; proof (split p x y x);", "张量消去"),
            ("linear x:A; goal A; proof (app x unit);", "函数应用不匹配"),
            ("linear x:A; goal A; proof missing;", "未声明"),
            ("linear x:A; goal B; proof x;", "目标为 B"),
        ]
        for text, msg in bad:
            with self.subTest(text=text), self.assertRaisesRegex(LedgerError, msg):
                p = parse(text)
                prove(p, p.proof)

    def test_sibling_scopes(self):
        p = parse("goal (A -o A) * (A -o A); proof (pair (fun x A x) (fun x A x));")
        a, b = prove(p, p.proof)["tree"]["children"]
        self.assertNotEqual(a["bind"], b["bind"])

    def test_rule_must_be_an_arrow(self):
        with self.assertRaisesRegex(LedgerError, "线性蕴含"):
            parse("rule f: A; goal A;")

    def test_type_associativity(self):
        p = parse("goal A * B * C -o D -o E;")
        self.assertEqual(str(p.goal), "(((A * B) * C) -o (D -o E))")

    def test_tampering(self):
        p = example("counter")
        original = prove(p, p.proof)
        cases = []
        for field, value in (("statement", ""), ("kind", "obstruction"), ("format", "bad"),
                             ("term", "(pair (app stamp red) (app stamp red))"), ("extra", 0)):
            c = deepcopy(original)
            c[field] = value
            cases.append(c)
        c = deepcopy(original)
        c["tree"]["children"][0]["linear"] = ["red"]
        cases.append(c)
        for c in cases:
            with self.subTest(c=c), self.assertRaises(LedgerError):
                replay(p, c)

    def test_obstruction_and_forgery(self):
        p = example("refuted")
        status, cert = Search(p, 0, 1).run()
        self.assertEqual(status, "REFUTED")
        replay(p, cert)
        for field, val in (("stock_weight", False), ("atom", "Ticket"), ("goal_weight", 2)):
            with self.subTest(field=field), self.assertRaises(LedgerError):
                replay(p, cert | {field: val})
        # 更换编目、注释或手写项不会改变定理指纹；改变库存则会。
        orig = example("counter")
        cert = prove(orig, orig.proof)
        same = parse("rule stamp: Ticket-o Receipt; linear blue:Ticket; linear red:Ticket; goal Receipt*Receipt;")
        replay(same, cert)
        with self.assertRaisesRegex(LedgerError, "指纹"):
            replay(parse("goal 1;"), cert)

    def test_search_soundness_and_bounds(self):
        for name in ("production", "closure", "one_use", "combined", "counter", "unit", "shared"):
            with self.subTest(name=name):
                p = example(name)
                status, term = Search(p, 7, 18000).run()
                self.assertEqual(status, "PROVED")
                replay(p, prove(p, term))
        p = example("production")
        self.assertEqual(Search(p, 7, 4).run(), ("UNKNOWN", "达到工作预算"))
        self.assertEqual(Search(example("exchange_reverse"), 2, 200).run()[0], "UNKNOWN")

    def test_negative_sign_of_arrow(self):
        p = parse("linear f:A -o B; linear a:A; goal B;")
        s, t = Search(p, 1, 20).run()
        self.assertEqual(s, "PROVED")
        replay(p, prove(p,t))
        impossible = parse("linear f:A -o B; goal B;")
        status, cert = Search(impossible, 0, 1).run()
        self.assertEqual((status, cert["atom"], cert["stock_weight"]), ("REFUTED", "A", -1))

    def test_persistent_tensor_values(self):
        p = parse("keep bundle:A*B; goal B*A;")
        status, t = Search(p, 4, 800).run()
        self.assertEqual(status, "PROVED")
        replay(p, prove(p, t))


if __name__ == "__main__":
    unittest.main()
