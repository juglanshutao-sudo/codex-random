"""Model tests include externally hand-listed topologies and exact internal-state oracles."""
import csv
import io
import itertools
from pathlib import Path
import random
import subprocess
import sys
import unittest

import bough

HERE = Path(__file__).resolve().parent


def read(text):
    return bough.read_matrix(io.StringIO(text))


def example(name):
    return read((HERE / "examples" / name).read_text(encoding="utf-8"))


def brute_quartet(cells, left):
    right = tuple(i for i in range(4) if i not in left)
    states = set.union(*cells)
    # Literal completions of unknown or ambiguous tips and both internal nodes.
    return min((tip[left[0]] != x) + (tip[left[1]] != x) + (x != y)
               + (y != tip[right[0]]) + (y != tip[right[1]])
               for tip in itertools.product(*cells) for x, y in itertools.product(states, repeat=2))


def oracle_five(cells):
    states = set.union(*cells)
    results = {}
    # Any five-tip unrooted binary tree has a central leaf and two disjoint cherries.
    for middle in range(5):
        rest = [i for i in range(5) if i != middle]
        for mate in rest[1:]:
            first = (rest[0], mate)
            second = tuple(i for i in rest if i not in first)
            best = min((x != y) + (y != z) + (y not in cells[middle])
                       + sum(x not in cells[i] for i in first)
                       + sum(z not in cells[i] for i in second)
                       for x, y, z in itertools.product(states, repeat=3))
            results[tuple(sorted((first, second)))] = best
    return results


class Model(unittest.TestCase):
    def test_complete_topologies_and_invariants_through_seven(self):
        for n, count in enumerate((1, 3, 15, 105, 945), 3):
            names = list("ABCDEFG"[:n])
            signatures = set()
            for edges in bough.topologies(n):
                degree = {}
                for a, b in edges:
                    degree[a] = degree.get(a, 0) + 1
                    degree[b] = degree.get(b, 0) + 1
                self.assertEqual([1] * n, [degree[i] for i in range(n)])
                self.assertEqual([3] * (n - 2), [v for k, v in degree.items() if k < 0])
                t = bough.prepare_tree(edges, names)
                self.assertEqual(len(t.splits), n - 3)
                self.assertEqual(len(set(t.splits)), n - 3)
                self.assertNotIn(t.splits, signatures)
                signatures.add(t.splits)
            self.assertEqual(len(signatures), count)

    def test_manual_quartet_conflict(self):
        r = bough.analyze(example("crossed.csv"))
        self.assertEqual([t["site_costs"] for t in r["trees"]], [[1, 2], [2, 1], [2, 2]])
        self.assertEqual(r["optimal"], ["T001", "T002"])
        self.assertEqual(r["strict"], [])
        self.assertEqual([s["trees"] for s in r["leave_one_out"]], [["T002"], ["T001"]])
        self.assertEqual([s["site_margins"] for s in r["splits"]], [[1,-1], [-1,1], None])

    def test_quartet_literal_completions(self):
        mat = read("site,A,B,C,D\none,x,x,y,y")
        trees = [bough.prepare_tree(e, mat.names) for e in bough.topologies(4)]
        for col in itertools.product(({0}, {1}, {0, 1}), repeat=4):
            masks = [sum(1 << n for n in opts) for opts in col]
            for tree in trees:
                self.assertEqual(bough.site_cost(tree, masks), brute_quartet(col, tree.splits[0]))

    def test_five_leaf_truth_multistate(self):
        rng = random.Random(1706)
        names = list("ABCDE")
        trees = [bough.prepare_tree(e, names) for e in bough.topologies(5)]
        for _ in range(64):
            masks = [rng.randrange(1, 8) for _ in names]
            col = [{i for i in range(3) if mask & 1 << i} for mask in masks]
            truth = oracle_five(col)
            self.assertEqual({t.splits: bough.site_cost(t, masks) for t in trees}, truth)

    def test_ferry_and_recompute_deletions(self):
        mat = example("river-ferry.csv")
        r = bough.analyze(mat)
        self.assertEqual((r["best_score"], len(r["optimal"])), (7, 2))
        self.assertEqual([s["left"] for s in r["splits"] if s["id"] in r["strict"]], [["D","E"]])
        for i, entry in enumerate(r["leave_one_out"]):
            alt = bough.analyze(bough.Matrix(mat.names, mat.sites[:i] + mat.sites[i+1:]))
            self.assertEqual((entry["score"], entry["trees"], entry["strict"]),
                             (alt["best_score"], alt["optimal"], alt["strict"]))

    def test_deleted_conflict_can_bring_back_a_losing_tree(self):
        r = bough.analyze(read("site,A,B,C,D\na,X,X,Y,Y\nb,X,X,Y,Y\nc,X,Y,X,Y"))
        self.assertEqual(r["optimal"], ["T001"])
        self.assertEqual(r["leave_one_out"][0]["trees"], ["T001", "T002"])
        self.assertEqual(r["leave_one_out"][0]["lost"], ["S01"])

    def test_blanket_missing_and_zero_remaining_sites(self):
        for text in ("site,A,B,C,D\nm,?,?,?,?", "site,A,B,C,D\nm,s,s,s,s"):
            r = bough.analyze(read(text))
            self.assertEqual(r["best_score"], 0)
            self.assertEqual((len(r["optimal"]), r["strict"]), (3, []))
            entry = r["leave_one_out"][0]
            self.assertEqual((entry["score"], entry["trees"], entry["strict"]), (0, r["optimal"], []))
        r = bough.analyze(read("site,A,B,C,D\na,X,X,Y,Y"))
        self.assertEqual(len(r["leave_one_out"][0]["trees"]), 3)

    def test_triads_known_omission_ambiguity_and_csv(self):
        r = bough.analyze(read("\ufeffsite,\"A,01\",B,O'Neil\r\ns1,∅,x,x\r\ns2,?,x,x\r\ns3,x|y,y,y\r\ns4,一,二,三\r\n"))
        self.assertEqual(r["trees"][0]["site_costs"], [1,0,0,2])
        self.assertEqual(r["trees"][0]["newick"], "('A,01','B','O''Neil');")
        self.assertEqual(r["splits"], [])

    def test_restricted_ambiguity_differs_from_missing(self):
        r = bough.analyze(read("site,A,B,C,D\nr,x|y,z,z,z\nm,?,z,z,z"))
        self.assertTrue(all(t["site_costs"] == [1, 0] for t in r["trees"]))

    def test_row_and_column_order(self):
        r = bough.analyze(example("crossed.csv"))
        alt = bough.analyze(read("site,D,A,C,B\n灯色,青,白,白,青\n渡口,津,浦,津,浦"))
        for key in ("optimal", "best_score", "strict", "witnesses"):
            self.assertEqual(r[key], alt[key])
        self.assertEqual([t["newick"] for t in r["trees"]], [t["newick"] for t in alt["trees"]])
        self.assertEqual(r["leave_one_out"], alt["leave_one_out"][::-1])

    def test_invalid_input(self):
        for content in ("", "site,A,B\nm,x,y", "site,A,A,B\ns,甲,乙,?",
                        "site,A,B,C\nx,,y,z", "site,A,B,C\ns,x|?,y,z",
                        "site,A,B,C\ns,x|x,y,z", "site,A,B,C\ns,x,y",
                        "site,A,B,C\ns,x,y,z\ns,z,z,z", "site,A,B,C",
                        "site,A,B,C\ns,x|,y,z", "site,A,B,C\ns,\"unterminated"):
            with self.subTest(content=content), self.assertRaises((ValueError, csv.Error)):
                read(content)


class Command(unittest.TestCase):
    def invoke(self, *args, data=None):
        return subprocess.run([sys.executable, "-B", str(HERE/"bough.py"), *args], input=data,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)

    def test_report_explains_conflicts_and_winners(self):
        text = self.invoke(str(HERE/"examples"/"river-ferry.csv")).stdout.decode()
        for phrase in ["「埠」A、B", "「津」C、D、E", "「客」A、C", "「人」B、D、E",
                       "「初|再」C", "「?」B", "「∅」D", "总变化数并列",
                       "T003 1 步　T006 2 步", "T006 1 步　T003 2 步",
                       "删 01 渡口　5 步 / 1 树　赢家 T006", "删 02 行人　5 步 / 1 树　赢家 T003"]:
            self.assertIn(phrase, text)

    def test_newick_and_invalid_cli(self):
        raw = (HERE/"examples"/"crossed.csv").read_bytes()
        result = self.invoke("-", "-f", "newick", data=raw)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(len(result.stdout.splitlines()), 2)
        self.assertTrue(all(line.endswith(b";") for line in result.stdout.splitlines()))
        bad = self.invoke("-", data=b"site,A,B,C\na,?,,?\n")
        self.assertEqual((bad.returncode, bad.stdout), (2, b""))
        self.assertIn("位点 a", bad.stderr.decode())


if __name__ == "__main__":
    unittest.main()
