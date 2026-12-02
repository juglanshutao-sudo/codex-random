import unittest
from itertools import product

from compact import Move, compare, greedy, replay, shape, validate
from followup import frontier
from run import cases, generate


def brute(layout, pins, budget, region_only=False):
    """Reference recursion over object rectangles, with no production move code."""
    names = sorted(set(layout) - {"."})
    sizes = tuple(layout.count(name) for name in names)
    starts = tuple(layout.index(name) for name in names)

    def visit(locations, paid):
        occupied = {i for start, size in zip(locations, sizes) for i in range(start, start + size)}
        empty = set(range(len(layout))) - occupied
        hole = max([0] + [end - start + 1 for start in empty for end in empty
                          if end >= start and set(range(start, end + 1)) <= empty])
        best = (hole, -paid)
        for k, (name, size, old) in enumerate(zip(names, sizes, locations)):
            if name in pins or paid + size > budget:
                continue
            available = empty | set(range(old, old + size))
            for new in range(len(layout) - size + 1):
                if region_only and any(min(old, new) < layout.index(pin) < max(old, new) for pin in pins):
                    continue
                if new != old and set(range(new, new + size)) <= available:
                    placed = locations[:k] + (new,) + locations[k + 1:]
                    best = max(best, visit(placed, paid + size))
        return best

    return visit(starts, 0)


class CompactionTests(unittest.TestCase):
    def test_all_registered_small_oracles(self):
        for row in cases():
            if row["family"] == "primary":
                continue
            layout, pins, budget = row["layout"], row["pins"], row["budget"]
            results = compare(layout, pins, budget, True)
            objective = brute(layout, pins, budget)
            self.assertEqual((results["exact"]["largest"], -results["exact"]["copied"]), objective)
            for plan in results.values():
                self.assertLessEqual((plan["largest"], -plan["copied"]), objective)

    def test_every_5_cell_layout_with_singletons(self):
        for flags in product((0, 1), repeat=5):
            layout = "".join(chr(97 + i) if f else "." for i, f in enumerate(flags))
            pins = "c" if flags[2] else ""
            oracle = compare(layout, pins, 2, True)["exact"]
            self.assertEqual((oracle["largest"], -oracle["copied"]), brute(layout, pins, 2))

    def test_opposite_sides(self):
        result = compare(".aP.", "P", 1, True)
        self.assertEqual([result[p]["largest"] for p in ("stable", "greedy", "exact")], [1, 2, 2])
        self.assertEqual([result[p]["copied"] for p in ("stable", "greedy", "exact")], [1, 1, 1])

    def test_memmove_and_skipped_big_object(self):
        self.assertEqual(compare(".aaaP", "P", 3)["stable"]["final"], "aaa.P")
        self.assertEqual(compare(".aaa..bP", "P", 1)["stable"]["final"], ".aaab..P")

    def test_illegal_moves(self):
        for move, cost in [(Move("P", 2, 0, 1), 2), (Move("a", 1, 2, 1), 2),
                           (Move("a", 1, 0, 1), 0), (Move("a", 0, 3, 1), 2)]:
            with self.assertRaises(ValueError):
                replay(".aP.", "P", cost, [move])

    def test_inputs(self):
        for layout, pins, budget in [("", "", 3), ("a.a", "", 1), (".aa", "b", 1),
                                     ("a!", "", 1), ("...", "", -1)]:
            with self.assertRaises(ValueError):
                validate(layout, pins, budget)
        with self.assertRaisesRegex(ValueError, "exact search"):
            compare("." * 13, "", 1, True)

    def test_matched_greedy_with_two_pins(self):
        for layout, pins in [(".aP.", "P"), ("a.Q..bbP.c", "PQ"), ("..a..b", "")]:
            result = replay(layout, pins, 4, greedy(layout, pins, 4, region_only=True))
            for move in result["moves"]:
                for pin in pins:
                    self.assertEqual(move["source"] < layout.index(pin), move["dest"] < layout.index(pin))
            if not pins:
                self.assertEqual(result, replay(layout, pins, 4, greedy(layout, pins, 4)))
        self.assertEqual(greedy(".aP.", "P", 1, region_only=True), [])

    def test_both_exact_frontiers_against_rectangles(self):
        for case in cases():
            if case["family"] != "oracle":
                continue
            layout, pins = case["layout"], case["pins"]
            for row in frontier(layout, pins, 4):
                for name in ("regional", "unrestricted"):
                    expected = brute(layout, pins, row["budget"], region_only=name == "regional")
                    observed = row[name]
                    self.assertEqual((observed["largest"], -observed["copied"]), expected)

    def test_gen_boundary_pin(self):
        self.assertEqual(generate(3, 9, 0, 2)[:2], "PP")
        self.assertEqual(generate(3, 9, 7, 2)[7:], "PP")
        self.assertEqual(len(generate(3, 9, 0, 2)), 9)

    def test_paired_inputs(self):
        rows = [r for r in cases() if r["family"] == "primary"]
        self.assertEqual(len(rows), 64)
        for a, b in zip(rows[::2], rows[1::2]):
            self.assertEqual(a["layout"], b["layout"])
            self.assertEqual(len(a["layout"]), 24)
            self.assertEqual(a["layout"][11:13], "PP")
            self.assertEqual(a["layout"], generate(int(a["case"]), 24, 11, 2))
            self.assertLessEqual(shape(a["layout"])[0], a["layout"].count("."))


if __name__ == "__main__":
    unittest.main()
