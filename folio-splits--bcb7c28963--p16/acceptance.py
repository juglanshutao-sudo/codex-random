"""Offline acceptance suite. Run from any cwd with python3 -B acceptance.py."""
from copy import deepcopy
import itertools
import json
import os
import random
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from folio import compare, verify
from newick import InputError, parse
from splits import candidate_pairs, crossing, span

BASE = Path(__file__).resolve().parent
EXAMPLES = BASE / "examples"


def five_leaf_oracle():
    # On five leaves every nontrivial edge has a two-leaf side (a cherry).
    # Two different cherries can coexist exactly when they are disjoint.
    labels = set("abcde")
    cherries = list(map(frozenset, itertools.combinations(sorted(labels), 2)))
    possibilities = [()] + [(x,) for x in cherries]
    possibilities += [(x, y) for x, y in itertools.combinations(cherries, 2) if x.isdisjoint(y)]
    for groups in possibilities:
        grouped = set().union(*groups)
        contents = ["(" + ",".join(sorted(g)) + ")" for g in groups]
        contents.extend(sorted(labels - grouped))
        yield frozenset(groups), parse("(" + ",".join(contents) + ");")


class Acceptance(unittest.TestCase):
    def test_six_external_hand_cases(self):
        cases = json.loads((EXAMPLES / "hand-cases.json").read_text())
        for c in cases:
            with self.subTest(case=c["purpose"]):
                r = compare(*map(parse, c["trees"]))
                self.assertEqual(r["rf"], c["rf"])
                self.assertEqual(bool(r["counts"]["incompatible_pairs"]), c["conflicts"])

    def test_exhaustive_676_ordered_pairs(self):
        cases = list(five_leaf_oracle())
        self.assertEqual(len(cases), 26)
        for (lg, lt), (rg, rt) in itertools.product(cases, repeat=2):
            with self.subTest(left=lg, right=rg):
                want = sum(bool(x & y) for x in lg-rg for y in rg-lg)
                r = compare(lt, rt)
                self.assertEqual(r["rf"], len(lg ^ rg))
                self.assertEqual(r["counts"]["incompatible_pairs"], want)
                self.assertEqual({frozenset(s["side"]) for s in r["splits"]}, lg | rg)
                for row in r["splits"]:
                    g = frozenset(row["side"])
                    partners = sum(g != h and bool(g & h) for h in (rg if g in lg else lg))
                    self.assertEqual(row["incompatible_partners"], partners)
                self.assertEqual(len(r["certificates"]), want)
                for cert in r["certificates"]:
                    four = sum(cert["left_quartet"], [])
                    self.assertEqual(len(set(four)), 4)
                    self.assertEqual(lt.quartet(lt.adjacency(), four), cert["left_quartet"])
                    self.assertEqual(rt.quartet(rt.adjacency(), four), cert["right_quartet"])

    def test_six_leaf_balanced_split_and_root_relocation(self):
        x = parse("(((a,b),c),((d,e),f));")
        y = parse("(a,b,(c,(f,(e,d))));")
        r = compare(x, y)
        self.assertFalse(r["same_root_partition"])
        self.assertEqual(r["relation"], "identical")
        self.assertEqual(r["counts"]["shared"], 3)
        self.assertIn(["a","b","c"], [row["side"] for row in r["splits"]])
        self.assertTrue(compare(y, parse("(b,(((d,e),f),c),a);"))["same_root_partition"])

    def test_mixed_resolution_and_conflict(self):
        r = compare(parse("((a,b),(c,d),e,f,g);"), parse("((a,f),(e,g),b,c,d);"))
        self.assertEqual(r["relation"], "incompatible")
        self.assertEqual(r["counts"]["incompatible_pairs"], 1)
        self.assertEqual([0, 0, 1, 1], sorted(s["incompatible_partners"] for s in r["splits"]))
        r = compare(parse("((a,b),c,d,e);"), parse("((c,d),a,b,e);"))
        self.assertEqual(r["relation"], "compatible_with_common_refinement")
        self.assertEqual(r["rf"], 2)

    def test_label_and_metadata_diagnostics(self):
        t = parse("[[x]y] (('中,文':+1e-2,'O''Brien')99:0,('a_b','a b')'meta');")
        self.assertEqual(set(t.leaves), {"中,文", "O'Brien", "a_b", "a b"})
        self.assertEqual(t.stats, dict(quoted_leaves=4, internal_labels=2, branch_lengths=2,
                                     comments=1, unary_nodes=0, root_degree=2))
        self.assertEqual(parse("(a_b,'a b');").leaves.keys(), {"a_b","a b"})
        self.assertEqual(parse("('a[b];:()','x''y');").leaves.keys(), {"a[b];:()", "x'y"})

    def test_invalid_newick_with_location(self):
        for src in ["", "();", "(a,);", "(,a);", "(a,,b);", "(a,b)", "(a,b));",
                    "(a,b);c;", "('broken,b);", "[foo", "(a[hi]x,b);", "('' ,a);",
                    "(a:NaN,b);", "(a:2e,b);", "(a:'2',b);", "(a,\n'a');", "];"]:
            with self.subTest(src=src), self.assertRaisesRegex(InputError, r"fixture:\d+:\d+:"):
                parse(src, "fixture")
        with self.assertRaisesRegex(InputError, r"fixture:2:1: duplicate leaf label"):
            parse("(a,\n'a');", "fixture")

    def test_deep_1300_and_small_trees(self):
        t = parse("(" * 1300 + "z" + ")" * 1300 + ";")
        self.assertEqual(t.stats["unary_nodes"], 1300)
        self.assertEqual(compare(t, parse("z;"))["relation"], "identical")
        comb = "(" * 1299 + "leaf0" + "".join(f",leaf{i})" for i in range(1,1300)) + ";"
        tree = parse(comb)
        splits, _ = tree.encode(sorted(tree.leaves))
        self.assertEqual(len(splits), 1297)
        for s in ["x;", "(x,y);", "(x,y,z);"]:
            self.assertEqual(compare(parse(s), parse(s))["counts"]["left"], 0)

    def test_witness_cap_and_tampering(self):
        lt = parse("((a,b),(c,d),(e,f));")
        rt = parse("((a,c),(b,e),(d,f));")
        hashes = ["l", "r"]
        for limit in [0,1,12]:
            report = compare(lt,rt,limit)
            self.assertEqual(report["counts"]["incompatible_pairs"], 6)
            self.assertEqual(len(report["certificates"]), min(limit, 6))
            report["input_sha256"] = hashes
            verify(report, lt, rt, hashes)
        bad = deepcopy(report)
        bad["certificates"][0]["right_quartet"] = bad["certificates"][0]["left_quartet"]
        with self.assertRaisesRegex(InputError, "recomputed"):
            verify(bad,lt,rt,hashes)
        bad = deepcopy(report)
        bad["counts"]["shared"] = False
        with self.assertRaisesRegex(InputError, "recomputed"):
            verify(bad,lt,rt,hashes)

    def test_range_index_preserves_crossing_order(self):
        rng = random.Random(276)
        n = 256
        full = (1 << n) - 1
        for layout in ["local", "mixed", "interleaved"]:
            def masks():
                result = set()
                while len(result) < 70:
                    if layout == "local":
                        lo = rng.randrange(n - 10)
                        bits = rng.sample(range(lo, lo + 10), 3)
                    elif layout == "interleaved":
                        bits = [rng.randrange(32), rng.randrange(n - 32, n)]
                    else:
                        bits = rng.sample(range(n), rng.randint(2, 24))
                    result.add(sum(1 << bit for bit in bits))
                return sorted(result)
            left, right = masks(), masks()
            reference, overlapping = [], []
            for a, b in itertools.product(left, right):
                if crossing(a, b, full):
                    reference.append((a, b))
                lo, hi = span(a)
                start, end = span(b)
                if max(lo, start) <= min(hi, end):
                    overlapping.append((a, b))
            candidates = list(candidate_pairs(left, right))
            self.assertEqual(candidates, overlapping)
            self.assertEqual(reference, [(a,b) for a,b in candidates if crossing(a,b,full)])
            if layout == "local":
                self.assertLess(len(candidates), len(left) * len(right) // 5)
            elif layout == "interleaved":
                self.assertEqual(len(candidates), len(left) * len(right))

    def test_scoped_reports_and_both_input_orders(self):
        trees = [parse("((Aa,Bb),(Cc,Dd),(Ee,Ff));"),
                 parse("((Aa,Cc),(Bb,Dd),(Ee,Ff));")]
        for left, right in itertools.permutations(trees):
            full = compare(left, right)
            small = compare(left, right, differences_only=True)
            self.assertEqual(small.pop("split_scope"), "differences")
            self.assertEqual(small["splits"], [s for s in full["splits"] if s["present"] != "both"])
            small["splits"] = full["splits"]
            self.assertEqual(small, full)
            self.assertEqual(full["rf"], 4)
            self.assertEqual(len(full["certificates"]), 4)
            for flag in [False, True]:
                report = compare(left, right, differences_only=flag)
                report["input_sha256"] = ["first", "second"]
                verify(report, left, right, report["input_sha256"])
        self.assertEqual(compare(trees[0], trees[0], differences_only=True)["splits"], [])

    def test_duplicate_report_fields(self):
        source = (BASE/"evidence"/"comparison.json").read_text()
        for field, valid in [("rf", 2), ("shared", 1), ("incompatible_partners", 1)]:
            token = f'"{field}": {valid}'
            self.assertIn(token, source)
            for first, last in [(valid,999), (999,valid), (valid,valid)]:
                with self.subTest(field=field, first=first, last=last):
                    edited = source.replace(token, f'"{field}": {first}, "{field}": {last}', 1)
                    process = subprocess.run(
                        [sys.executable, "-B", str(BASE/"folio.py"), "verify", "-",
                         str(EXAMPLES/"left.nwk"), str(EXAMPLES/"right.nwk")],
                        text=True, input=edited, capture_output=True)
                    self.assertEqual(process.returncode, 2)
                    self.assertIn(f"duplicate JSON field {field!r}", process.stderr)
                    self.assertEqual(process.stdout, "")

    def test_cli_export_reopen_verify_misuse(self):
        def cli(*args, stdin=None):
            return subprocess.run([sys.executable, "-B", str(BASE/"folio.py"), *args], input=stdin,
                                  text=True, capture_output=True, env={**os.environ,"PYTHONUTF8":"1"})
        left = EXAMPLES/"left.nwk"
        right = EXAMPLES/"right.nwk"
        with tempfile.TemporaryDirectory() as out:
            result = Path(out)/"result.json"
            export = cli("compare", left, right, "--format", "json", "-o", result)
            self.assertEqual(export.returncode, 0, export.stderr)
            self.assertIn("RF=2", cli("verify", result, left, right).stdout)
            self.assertEqual(cli("verify", result, right, left).returncode, 2)
            orig = result.read_bytes()
            bad = cli("compare", EXAMPLES/"duplicate.nwk", right, "--format","json","-o",result)
            self.assertEqual(bad.returncode, 2)
            self.assertIn("duplicate leaf",bad.stderr)
            self.assertEqual(result.read_bytes(), orig)
            self.assertIn("leaf sets differ", cli("compare", "-", right, stdin="(a,b);").stderr)
            self.assertIn("RF 2", cli("compare", "-", right, stdin=left.read_text()).stdout)
            self.assertEqual(cli("compare",left,right,"-o",left).returncode, 2)
            self.assertEqual(cli("compare","-","-",stdin="").returncode,2)
            result.write_text("{}")
            self.assertEqual(cli("verify",result,left,right).returncode,2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
