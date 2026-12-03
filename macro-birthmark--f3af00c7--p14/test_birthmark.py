import json
from pathlib import Path
import subprocess
import sys
import unittest

from birthmark import LanguageError, run


def example(stem):
    return (Path(__file__).parent / "examples" / (stem + ".sexpr")).read_text()


class BirthmarkTests(unittest.TestCase):
    def test_argument_not_captured(self):
        src = example("capture")
        self.assertEqual(run(src)["result"], 10)
        self.assertEqual(run(src, "naive")["result"], 1)

    def test_definition_and_use(self):
        src = example("definition")
        report = run(src)
        self.assertEqual(report["result"], 55)
        self.assertEqual(run(src, "naive")["result"], 100)
        k = [r for r in report["references"] if r["name"] == "k"]
        self.assertEqual([r["binding"] for r in k], [1, 3])
        self.assertEqual([r["trail"] for r in k], [["1:template"], ["1:argument/e"]])

    def test_nested_freshness_and_hand_expansion(self):
        report = run(example("nested"))
        self.assertEqual(report["result"], run(example("handwritten"))["result"])
        self.assertEqual(report["result"], 12)
        self.assertEqual(run(example("nested"), "naive")["result"], 3)
        self.assertEqual([c["stack"] for c in report["calls"]], [[1], [1, 2]])
        self.assertEqual(len({c["intro"] for c in report["calls"]}), 2)
        t = [r for r in report["references"] if r["name"] == "t"]
        self.assertEqual([r["binding"] for r in t], [3, 4, 1])

    def test_rename_at_use_and_in_template(self):
        for outer in ["t", "temp", "临时值"]:
            for local in ["t", "temp", "临时值"]:
                src = f"(let {outer} 11 (macro (m x) (let {local} 3 (+ {local} x)) (m {outer})))"
                self.assertEqual(run(src)["result"], 14)

    def test_explicit_binder_parameter(self):
        self.assertEqual(run("(macro (bind name e) (let name 5 e) (bind z z))")["result"], 5)

    def test_macro_name_resolves_at_definition(self):
        src = "(macro (helper) 4 (macro (m) (helper) (macro (helper) 9 (m))))"
        self.assertEqual(run(src)["result"], 4)
        self.assertEqual(run(src, "naive")["result"], 9)

    def test_nested_macro_builder(self):
        src = "(let v 9 (macro (make arg) (macro (f v) (+ v arg) (f 2)) (make v)))"
        self.assertEqual(run(src)["result"], 11)

    def test_nested_template_shadows_outer_formal_only_in_template(self):
        for mode in ("hygienic", "naive"):
            self.assertEqual(run(example("shadow"), mode)["result"], 15)
            for inner in ("x", "y", "形参"):
                src = f"(macro (outer x) (macro (inner {inner}) {inner} (inner 5)) (outer 9))"
                self.assertEqual(run(src, mode)["result"], 5)

    def test_nested_template_open_reference_and_three_levels(self):
        src = """(macro (a x free)
                    (macro (b x)
                      (macro (c x) (+ x free) (+ x (c 1)))
                      (+ x (b 2)))
                    (a 4 8))"""
        for mode in ("naive", "hygienic"):
            self.assertEqual(run(src, mode)["result"], 15)

    def test_nested_invalid_declarations(self):
        for inner in ("(m x x)", "(m 9)"):
            for mode in ("hygienic", "naive"):
                with self.assertRaises(LanguageError):
                    run(f"(macro (outer x) (macro {inner} 0 1) (outer 9))", mode)

    def test_generated_macro_name_parameter(self):
        src = "(macro (outer name x) (macro (name x) x (name 5)) (outer f 9))"
        self.assertEqual(run(src)["result"], 5)

    def test_rhs_is_outside_binder(self):
        self.assertEqual(run("(let x 2 (let x (+ 1 x) x))")["result"], 3)

    def test_unused_argument_is_syntax(self):
        self.assertEqual(run("(macro (m x) 4 (m absent))")["result"], 4)

    def test_diagnostics(self):
        for src, message in [("(+ 1", "缺少右括号"), ("()", "需要操作符"),
                             ("(let t t t)", "未绑定"), ("(macro (m x x) x 0)", "重名"),
                             ("(macro (m x) x (m))", "实参"), ("(let macro 1 2)", "标识符"),
                             ("(macro (m) 2 m)", "实际 macro"), ("(let m 2 (m))", "实际 value")]:
            with self.subTest(src=src), self.assertRaisesRegex(LanguageError, message):
                run(src)

    def test_recursion_budget(self):
        with self.assertRaisesRegex(LanguageError, "预算 4 已用尽"):
            run(example("budget"), limit=4)
        self.assertEqual(run("(macro (m) 0 (m))", limit=1)["result"], 0)

    def test_unbound_definition_does_not_acquire_caller_binding(self):
        src = "(macro (m) k (let k 20 (m)))"
        with self.assertRaisesRegex(LanguageError, "未绑定 k"):
            run(src)
        self.assertEqual(run(src, "naive")["result"], 20)

    def test_repeated_position_decisions(self):
        q = run(example("nested"), position="3:17")
        self.assertEqual(q["result"], 12)
        self.assertEqual([m["reference"]["binding"] for m in q["matches"]], [3, 4])
        self.assertEqual([[c["use"] for c in m["calls"]] for m in q["matches"]],
                         [["4:6"], ["4:6", "4:12"]])
        self.assertEqual(q["matches"][1]["candidates"][1],
                         dict(binding=3, at="3:10", reason="missing-scopes", missing=[3, 4]))

    def test_decisions_for_actual_argument(self):
        for mode, binding in (("naive", 4), ("hygienic", 1)):
            m, = run(example("nested"), mode, position="4:17")["matches"]
            self.assertEqual(m["reference"]["binding"], binding)
            self.assertEqual(m["reference"]["trail"], ["1:argument/e", "2:argument/e"])
            self.assertEqual([c["reason"] for c in m["candidates"]].count("selected"), 1)

    def test_position_boundary_and_unused_reference(self):
        self.assertEqual(run("(macro (m x) 4 (m unbound))", position="1:19")["matches"], [])
        self.assertEqual(run("(let x 1 x)", position="1:6")["matches"], [])
        with self.assertRaisesRegex(LanguageError, "查询位置格式"):
            run("0", position="-1:3")

    def test_cli_explain_json(self):
        proc = subprocess.run([sys.executable, str(Path(__file__).with_name("birthmark.py")),
                               "-", "--explain", "3:17", "--json"], input=example("nested"),
                              text=True, capture_output=True, check=True)
        h, n = json.loads(proc.stdout)
        self.assertEqual([h["result"], n["result"]], [12, 3])
        self.assertEqual([len(h["matches"]), len(n["matches"])], [2, 2])

    def test_cli_json(self):
        proc = subprocess.run([sys.executable, str(Path(__file__).with_name("birthmark.py")), "-", "--json"],
                              input=example("nested"), text=True, capture_output=True, check=True)
        self.assertEqual([r["result"] for r in json.loads(proc.stdout)], [12, 3])


if __name__ == "__main__":
    unittest.main()
