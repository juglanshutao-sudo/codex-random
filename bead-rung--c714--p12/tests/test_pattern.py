import copy
import unittest

import pattern as p


def tiny(travel="east"):
    return dict(format=p.DRAFT, title="Named pins", around=4, start_column=1,
                travel=travel, copies=1, rows=["ABCD", "EFGH", "IJKL"],
                palette={s: {"name": s, "hex": "#004566"} for s in "ABCDEFGHIJKL"})


class GeometryTests(unittest.TestCase):
    def test_independent_needle_tables(self):
        for travel, expected in [("east", "KJILGFEHDCBA"), ("west", "KLIJFGHEBCDA")]:
            with self.subTest(travel=travel):
                draft = tiny(travel)
                order = p.compile_pattern(draft)
                self.assertEqual(order["load_runs"], [[s, 1] for s in expected])
                self.assertEqual(p.unwind(order), draft)

    def test_phase_moves_across_repeats(self):
        draft = tiny()
        draft.update(rows=["ABCD"], copies=3)
        meta, rows, needle = p.decode(p.compile_pattern(draft))
        self.assertEqual(needle, "CBADCBADDCBA")
        self.assertEqual(rows, ["ABCD"] * 3)
        self.assertEqual(meta["copies"], 3)

    def test_phase_closes_after_twice_the_circumference(self):
        for around in (3, 4, 7, 12):
            for travel in ("east", "west"):
                meta = dict(around=around, travel=travel, start_column=around)
                cells = list(p.positions(meta, 2 * around + 1))
                self.assertEqual(len(cells), len(set(cells)))
                self.assertEqual(cells[0][1], cells[-around][1])

    def test_altered_copy_preserves_observation(self):
        draft = tiny()
        draft.update(rows=["ABCD"], copies=3)
        order = p.compile_pattern(draft)
        order["load_runs"][0][0] = "L"
        decoded = p.unwind(order)
        self.assertEqual(decoded["copies"], 1)
        self.assertEqual(decoded["rows"], ["ABCD", "ABCD", "ABLD"])

    def test_bad_counts_and_invalid_rows(self):
        order = p.compile_pattern(tiny())
        for value in (0, True, -1, 1.2, 10**8, "1"):
            bad = copy.deepcopy(order)
            bad["load_runs"][0][1] = value
            with self.subTest(value=value), self.assertRaises(p.PatternError):
                p.decode(bad)
        draft = tiny()
        draft["rows"][0] = "ABCX"
        with self.assertRaisesRegex(p.PatternError, "round 1"):
            p.compile_pattern(draft)

    def test_closed_run_across_round_boundary(self):
        draft = tiny()
        draft["rows"] = ["AAAA", "AAAA"]
        self.assertEqual(p.compile_pattern(draft)["load_runs"], [["A", 8]])
