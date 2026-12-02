import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

import terrace as app


def terminal(lhs, token):
    return {"lhs": lhs, "token": token}


def binary(lhs, left, right):
    return {"lhs": lhs, "pair": [left, right]}


def grammar(*rules, start="S"):
    return app.Grammar({"start": start, "rules": list(rules)})


def catalan(k):
    return math.comb(2 * k, k) // (k + 1)


def leftmost_oracle(rules, tokens):
    """Enumerate bounded leftmost rewrite histories without a chart or span splits."""
    agenda = [([("N", "S")], ())]
    histories = set()
    while agenda:
        form, history = agenda.pop()
        if len(form) > len(tokens):
            continue
        position = next((i for i, (kind, _) in enumerate(form) if kind == "N"), len(form))
        if [value for _, value in form[:position]] != list(tokens[:position]):
            continue
        if position == len(form):
            if position == len(tokens):
                histories.add(history)
            continue
        for number, rule in enumerate(rules, 1):
            if rule["lhs"] != form[position][1]:
                continue
            if "token" in rule:
                replacement = [("T", rule["token"])]
            else:
                replacement = [("N", symbol) for symbol in rule["pair"]]
            agenda.append((form[:position] + replacement + form[position + 1:], history + (number,)))
    return histories


class ForestTests(unittest.TestCase):
    def test_catalan_full_precision_and_high_rank(self):
        g = grammar(binary("S", "S", "S"), terminal("S", "a"))
        f = g.parse(["a"] * 40)
        self.assertEqual(f.count, catalan(39))
        self.assertGreater(f.count, 2 ** 64)
        self.assertEqual(f.node_count, 820)
        witness = f.witness(f.count)
        self.assertEqual(witness["steps"][0]["split"], 39)
        self.assertEqual([s["rhs"][0] for s in witness["steps"] if s["kind"] == "token"], ["a"] * 40)

    def test_rank_schedules_left_major_right_minor_within_split(self):
        g = grammar(binary("S", "X", "X"), binary("X", "A", "A"), binary("X", "B", "B"),
                    terminal("A", "a"), terminal("B", "a"))
        f = g.parse(["a"] * 4)
        histories = [[s["rule"] for s in f.witness(k)["steps"]] for k in range(1, 5)]
        self.assertEqual(histories, [[1,l,l+2,l+2,r,r+2,r+2] for l, r in [(2,2),(2,3),(3,2),(3,3)]])
        for bad in (0, 5, -1, True):
            with self.subTest(rank=bad), self.assertRaises(ValueError):
                f.witness(bad)

    def test_every_rank_matches_leftmost_rewrite_enumeration(self):
        rules = [binary("S","A","S"), binary("S","S","B"), binary("S","A","B"),
                 binary("A","A","A"), terminal("A","a"), terminal("S","b"),
                 terminal("B","b"), terminal("A","b")]
        g = grammar(*rules)
        for n in range(5):
            for tokens in itertools.product(("a", "b"), repeat=n):
                oracle = leftmost_oracle(rules, tokens)
                f = g.parse(list(tokens))
                histories = {tuple(s["rule"] for s in f.witness(k)["steps"]) for k in range(1, f.count+1)}
                with self.subTest(tokens=tokens):
                    self.assertEqual(f.count, len(oracle))
                    self.assertEqual(histories, oracle)

    def test_duplicate_rules_are_set_semantics_even_when_ids_have_gaps(self):
        g = grammar(binary("S","A","A"),binary("S","A","A"),terminal("A","S"),terminal("A","S"))
        f = g.parse(["S", "S"])
        self.assertEqual(f.count, 1)
        self.assertEqual([s["rule"] for s in f.witness(1)["steps"]], [1,3,3])
        self.assertEqual(g.duplicates, [2,4])

    def test_extra_dead_rules_do_not_add_chart_pair_probes(self):
        base = [binary("S","S","S"), terminal("S","a")]
        noise = [binary(f"U{i}", f"U{i}", f"U{i}") for i in range(1200)]
        for rules in (base, base + noise):
            f = grammar(*rules).parse(["a"] * 18)
            # One viable symbol pair per split, C(n+1,3) splits.
            self.assertEqual(getattr(f, "pair_probes", None), math.comb(19, 3))
            self.assertEqual((f.count, f.node_count, f.family_count), (129644790, 171, 987))

    def test_index_preserves_rule_order_and_unreachable_productive_symbols(self):
        rules = [terminal("A","x"), terminal("B","x"), terminal("C","x"),
                 binary("S","C","C"), binary("D","A","A"), binary("S","A","A"),
                 binary("S","B","B"), binary("S","A","A")]
        # Reordering by RHS bucket would put A before C. D must remain in the chart.
        for extra in ([], [binary(f"U{i}",f"U{i}",f"U{i}") for i in range(20)]):
            f = grammar(*rules, *extra).parse(["x", "x"])
            self.assertEqual([f.witness(k)["steps"][0]["rule"] for k in (1,2,3)], [4,6,7])
            self.assertEqual(f.chart()[-1]["symbols"], {"D":"1", "S":"3"})

    def test_empty_sentence_and_lexical_boundaries(self):
        g = grammar({"lhs":"S","epsilon":True}, terminal("S", "a b"))
        self.assertEqual(g.parse([]).witness(1)["steps"][0]["kind"], "epsilon")
        self.assertEqual(g.parse(["a b"]).count, 1)
        self.assertEqual(g.parse(["a","b"]).count, 0)
        self.assertEqual(grammar(terminal("S","a")).parse([]).count, 0)
        with self.assertRaises(ValueError):
            g.parse(["x"]).witness(1)

    def test_compare_disjoint_changes_with_relabeled_leaves(self):
        f = grammar(binary("S","X","X"), binary("X","A","A"), binary("X","B","B"),
                    terminal("A","x"),terminal("B","x")).parse(["x"] * 4)
        result = f.compare(1, 4)
        self.assertEqual(result["minimal_choices"], [[0,2], [2,4]])
        rows = {tuple(row["span"]): row for row in result["differences"]}
        self.assertEqual(set(rows), {(0,2),(2,4),(0,1),(1,2),(2,3),(3,4)})
        self.assertEqual((rows[1,2]["first"]["lhs"],rows[1,2]["second"]["lhs"]), ("A","B"))

    def test_reject_non_cnf_bad_symbols_and_input_shapes(self):
        bad = [
            {"start":"S","rules":[binary("S","X","S")]},
            {"start":"S","rules":[terminal("S","")]},
            {"start":"S","rules":[{"lhs":"S","rhs":["A"]}]},
            {"start":"S","rules":[{"lhs":"S","pair":["S"]}]},
            {"start":"S","rules":[terminal("S","a"),{"lhs":"A","epsilon":True}]},
            {"start":"S","rules":[binary("S","S","S"),{"lhs":"S","epsilon":True}]},
            {"start":"S","rules":[{"lhs":"S","epsilon":1}]},
            {"start":"X","rules":[terminal("S","a")]},
        ]
        for item in bad:
            with self.subTest(item=item), self.assertRaises(ValueError):
                app.Grammar(item)
        for tokens in ("ab", [""], [False], {}):
            with self.subTest(tokens=tokens), self.assertRaises(ValueError):
                grammar(terminal("S","a")).parse(tokens)


class CliTests(unittest.TestCase):
    root = Path(__file__).resolve().parent

    def cli(self, *args, stdin=None):
        return subprocess.run([sys.executable, "-B", str(self.root/"terrace.py"), *args],
                              cwd=self.root, text=True, input=stdin, capture_output=True)

    def test_attachment_cli_reads_stdin_replays_both_derivations(self):
        r = self.cli("examples/attachment.json", "-", "--tree", "1", "--tree", "2", "--chart", "--json",
                     stdin='["I","saw","foxes","with","binoculars"]')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout, "CLI 应输出解析结果")
        data = json.loads(r.stdout)
        self.assertEqual((data["count"], data["chart"][-1]["span"]), ("2", [0,5]))
        self.assertEqual([w["steps"][2]["rule"] for w in data["witnesses"]], [2,3])
        self.assertIn('(PP (P "with")', data["witnesses"][1]["tree"])

    def test_compare_reports_shared_rule_and_one_sided_attachment_spans(self):
        args = ("examples/attachment.json", '["I","saw","foxes","with","binoculars"]')
        r = self.cli(*args, "--compare", "1", "2", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        comparison = json.loads(r.stdout)["comparison"]
        self.assertEqual(comparison["minimal_choices"], [[1,5]])
        rows = {tuple(row["span"]): row for row in comparison["differences"]}
        self.assertEqual(set(rows), {(1,5), (1,3), (2,5)})
        self.assertEqual([rows[1,5][side]["rule"] for side in ("first","second")], [2,3])
        self.assertEqual([rows[1,5][side]["split"] for side in ("first","second")], [2,3])
        self.assertIsNone(rows[1,3]["first"])
        self.assertIsNone(rows[2,5]["second"])

    def test_compare_nested_splits_and_identical_ranks(self):
        args = ("examples/catalan.json", json.dumps(["a"] * 6))
        for ranks in (("1","17"),("17","1")):
            r = self.cli(*args, "--compare", *ranks, "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            report = json.loads(r.stdout)["comparison"]
            self.assertEqual(report["minimal_choices"], [[2,6]])
            top = report["differences"][0]
            self.assertEqual(top["span"], [0,6])
            self.assertEqual({top["first"]["rule"], top["second"]["rule"]}, {1})
            self.assertEqual({top["first"]["split"], top["second"]["split"]}, {1,2})
        r = self.cli(*args, "--compare", "3", "3", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["comparison"]["differences"], [])
        self.assertEqual(self.cli(*args, "--compare", "0","1").returncode, 2)

    def test_invalid_rank_and_unrecognized_tokens_have_distinct_outcomes(self):
        r = self.cli("examples/catalan.json", '["a"]', "--tree", "2")
        self.assertEqual(r.returncode, 2)
        self.assertFalse(r.stdout)
        r = self.cli("examples/catalan.json", '["?"]', "--json")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(json.loads(r.stdout)["count"], "0")

    def test_invalid_json_and_duplicate_object_keys_cli(self):
        for invalid in ('[] []', '{"x":1,"x":2}', '[""]'):
            r = self.cli("examples/catalan.json", invalid)
            self.assertEqual(r.returncode, 2, invalid)
            self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
