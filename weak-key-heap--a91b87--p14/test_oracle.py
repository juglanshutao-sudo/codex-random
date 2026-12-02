"""Independent model: intersect every closed candidate set of object IDs."""
from itertools import combinations
import random
import unittest

from heap import collect


def least_model(nodes, roots, strong, entries):
    answer = set(nodes)
    for size in range(len(nodes) + 1):
        for group in combinations(nodes, size):
            choice = set(group)
            if not roots <= choice:
                continue
            if any(a in choice and b not in choice for a, b in strong):
                continue
            if any(t in choice and k in choice and v not in choice for (t, k), v in entries.items()):
                continue
            answer.intersection_update(choice)
    return answer


class SemanticTests(unittest.TestCase):
    def test_model_intersection(self):
        rng = random.Random(919)
        for case in range(600):
            names = list("abcdef"[:rng.randrange(7)])
            nodes = set(names)
            roots = {n for n in names if rng.random() < .25}
            strong = {(a, b) for a in names for b in names if rng.random() < .13}
            weak = {(a, b) for a in names for b in names if rng.random() < .11}
            entries = {(a, b): rng.choice(names) for a in names for b in names if rng.random() < .18}
            report = collect(nodes, roots, strong, weak, entries)
            with self.subTest(case=case):
                expected = least_model(names, roots, strong, entries)
                self.assertEqual(set(report["live"]), expected)
                self.assertEqual(report["cleared_weak"],
                                 [list(x) for x in sorted(weak) if x[0] in expected and x[1] not in expected])
                self.assertEqual(report["removed_entries"],
                                 [[t, k, v] for (t, k), v in sorted(entries.items())
                                  if t in expected and k not in expected])
                # Rebuild a legal proof using only previously justified objects.
                justified = set()
                for n, reason in report["witness"].items():
                    kind = reason["kind"]
                    if kind == "root":
                        self.assertIn(n, roots)
                    elif kind == "entry":
                        t, k = reason["table"], reason["key"]
                        self.assertTrue({t, k} <= justified and entries[t, k] == n)
                        for p in (t, k):
                            self.assertLess(report["witness"][p]["round"], reason["round"])
                    else:
                        self.assertEqual(kind, "strong")
                        self.assertIn((reason["from"], n), strong)
                        self.assertIn(reason["from"], justified)
                    self.assertIn(n, report["rounds"][reason["round"]])
                    justified.add(n)
                self.assertEqual(justified, expected)

    def test_table_can_itself_be_conditionally_retained(self):
        report = collect(set("ABCTV"), set("AT"), set(), {("T", "V")},
                         {("B", "A"): "V", ("T", "A"): "B", ("C", "A"): "C"})
        self.assertEqual(report["rounds"], [["A", "T"], ["B"], ["V"]])
        self.assertEqual(report["blocked_entries"],
                         [{"table": "C", "key": "A", "value": "C", "missing": ["table"]}])

    def test_in_place_scan_depends_on_entry_order(self):
        entries = {("T", "B"): "C", ("T", "A"): "B"}
        def simulate(mapping):
            return collect(set("ABCT"), set("AT"), set(), set(), mapping)
        first = simulate(entries)
        second = simulate(dict(reversed(entries.items())))
        self.assertEqual(first["one_pass"]["missed"], ["C"])
        self.assertEqual(second["one_pass"]["missed"], [])
        self.assertEqual(first["rounds"], second["rounds"])
