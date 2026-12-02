import itertools
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from mill import MAX_DFA, MAX_RULES, Machine, MillError, Rule
from token_mill import load_rules, machine_table, trace


ROOT = Path(__file__).resolve().parents[1]


def words(alphabet, longest):
    for n in range(longest + 1):
        yield from map("".join, itertools.product(alphabet, repeat=n))


def oracle(patterns, rules, s):
    # Fullmatch every candidate prefix so Python's leftmost alternative cannot
    # silently substitute its own priority for the scanner's longest match.
    result = []
    i = 0
    while i < len(s):
        choices = [(end, -idx) for end in range(i + 1, len(s) + 1)
                   for idx, pat in enumerate(patterns) if pat.fullmatch(s[i:end])]
        if not choices:
            return "error", i
        end, neg_idx = max(choices)
        rule = rules[-neg_idx]
        result.append((i, end, rule.name, s[i:end], rule.skip))
        i = end
    return result


def scan_result(m, s):
    try:
        return [(t["start"], t["end"], t["rule"], t["text"], t["skip"])
                for t in m.scan(s, show_skipped=True)]
    except MillError as exc:
        if exc.detail["code"] != "unmatched":
            raise
        return "error", exc.detail["offset"]


class EngineTest(unittest.TestCase):
    def test_finite_oracle(self):
        rng = random.Random(90210)
        atoms = ["a", "b", "c", "[ab]", "[b-c]", "(a|b)", "(ab|b)", "(c|ba)"]
        inputs = list(words("abc", 4))
        cases = 0
        for _ in range(64):
            rules = [Rule("T" + str(i), rng.choice(atoms) + rng.choice(atoms + ["", "b*",
                            "a?", "(ac|b)+", "(a|bc)*"]), bool(i % 2)) for i in range(4)]
            m = Machine(rules)
            pats = [re.compile(r.pattern, re.ASCII) for r in rules]
            report = m.inspect()
            found = {tuple(d["pair"]): d for d in report["conflicts"]}
            expected = {}
            for s in inputs:
                with self.subTest(rules=rules, s=s):
                    self.assertEqual(scan_result(m, s), oracle(pats, rules, s))
                accepting = [r.name for r, p in zip(rules, pats) if p.fullmatch(s)]
                for pair in itertools.combinations(accepting, 2):
                    expected.setdefault(pair, s)
                cases += 1
            for pair, s in expected.items():
                self.assertEqual(found[pair]["input"], s)
            for pair, d in found.items():
                s = d["input"]
                self.assertEqual(d["accepts"], [r.name for r, p in zip(rules, pats) if p.fullmatch(s)])
                self.assertEqual(m.scan(s, show_skipped=True)[0]["rule"], d["winner"])
                if len(s) <= 4:
                    self.assertEqual(expected[pair], s)
            for rec in report["rules"]:
                if rec["win"] is not None:
                    self.assertEqual(m.scan(rec["win"], show_skipped=True)[0]["rule"], rec["name"])
        self.assertEqual(cases, 7744)

    def test_priority_and_rollback(self):
        m = Machine(load_rules(ROOT / "examples/rules.json"))
        rules = {x["name"]: x for x in m.inspect()["rules"]}
        self.assertEqual(rules["OLD_IF"]["status"], "shadowed")
        self.assertEqual(rules["NAME"]["loss"], "if")
        self.assertEqual(len(m.inspect()["conflicts"]), 3)
        self.assertEqual([t["rule"] for t in m.scan("if if2 == 7")], ["IF","NAME","EQEQ","NUMBER"])
        self.assertEqual(m.scan(""), [])
        r = Machine(load_rules(ROOT / "examples/rollback.json"))
        self.assertEqual([t["text"] for t in r.scan("abc")], list("abc"))
        self.assertEqual(trace(r,"abc")["decision"]["end"], 1)
        self.assertEqual(trace(r,"abcd")["decision"]["end"], 4)

    def test_complement_hex_and_table(self):
        rules = [Rule("CTRL", r"[\x00-\x1f\x7f]+"), Rule("REST", r"[^A-Ya-y]"), Rule("ANY", ".")]
        m = Machine(rules)
        t = machine_table(m)
        pats = [re.compile(r.pattern, re.ASCII) for r in rules]
        for code in range(128):
            c = chr(code)
            col, = [j for j, group in enumerate(t["classes"]) if any(lo <= code <= hi for lo, hi in group)]
            state = t["states"][0]["next"][col]
            self.assertNotEqual(state, -1)
            self.assertEqual(t["states"][state]["accepts"],
                             [r.name for r, p in zip(rules, pats) if p.fullmatch(c)])
        for pattern in (r"\.", r"\\", r"[\]\-]", r"[-a]", r"[a-]", r"\$", r"\{"):
            m = Machine([Rule("R", pattern)])
            for code in range(128):
                c = chr(code)
                self.assertEqual(isinstance(scan_result(m, c), list), bool(re.fullmatch(pattern, c)))

    def test_precise_errors(self):
        for pattern in ("a(", "[^]", "[]", r"\d", r"\xFF", "a**", "a|", "(?=a)", "a{3}",
                        "^a", "a$", "[z-a]", "()", r"[^\x00-\x7F]"):
            with self.subTest(pattern=pattern), self.assertRaises(MillError) as ctx:
                Machine([Rule("B", pattern)])
            self.assertEqual(ctx.exception.detail["code"], "pattern_syntax")
            self.assertIn("pattern_offset", ctx.exception.detail)
        for pattern in ("a?", "(a*|b)+", "(a?b*)*"):
            with self.assertRaises(MillError) as ctx:
                Machine([Rule("B", pattern)])
            self.assertEqual(ctx.exception.detail["code"], "nullable")
        with self.assertRaises(MillError) as ctx:
            Machine([Rule("A","a")]).scan("aa!")
        self.assertEqual(ctx.exception.detail["offset"], 2)
        self.assertEqual(ctx.exception.detail["character"], "!")
        with self.assertRaises(MillError) as ctx:
            Machine([Rule("A","a")]).scan("aaé")
        self.assertEqual(ctx.exception.detail["code"], "input_alphabet")

    def test_budget(self):
        with self.assertRaises(MillError) as ctx:
            Machine([Rule("LONG", "(a|b)*a" + "(a|b)" * 11)])
        self.assertEqual(ctx.exception.detail["code"], "dfa_limit")
        with self.assertRaises(MillError):
            Machine([Rule("k"+str(i),"a") for i in range(MAX_RULES + 1)])

    def test_cli(self):
        def cli(*args, data=b""):
            return subprocess.run([sys.executable, str(ROOT / "token_mill.py"), *map(str,args)],
                                  input=data, capture_output=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE":"1"})
        rules = ROOT / "examples/rules.json"
        out = cli("scan", rules, "-", "--show-skipped", data=b"if\r\nif2")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout)[1]["text"], "\r\n")
        for args, data, code in [
            (("scan",rules,"-"),b"if\xff","encoding"), (("scan",rules,"-"),b"##","unmatched"),
            (("inspect","-"),b'{"rules":[],"rules":[]}',"spec"),
            (("inspect","-"),b"[","spec_json"), (("inspect",ROOT/"examples/bad.json"),b"","nullable"),
            (("scan","-","-"),b"","spec"), (("inspect",ROOT/"examples/missing"),b"","io")]:
            p = cli(*args, data=data)
            self.assertEqual((p.returncode,p.stdout,json.loads(p.stderr)["error"]["code"]), (2,b"",code))


if __name__ == "__main__":
    unittest.main()
