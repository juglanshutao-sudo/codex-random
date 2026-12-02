import random
import unittest

try:
    from workbook import Workbook
except ImportError:
    Workbook = None


class WorkbookTests(unittest.TestCase):
    def book(self, cells):
        self.assertIsNotNone(Workbook, "workbook engine is required")
        return Workbook(cells)

    def test_cycle_witness_and_repair(self):
        b = self.book({"A1": 1, "B1": "=A1+1", "C1": "=A1+2", "D1": "=B1+C1", "E1": "=D1*2", "Z1": 9})
        t = b.edit({"A1": "=D1"})
        self.assertEqual(set(t["order"]), {"A1","B1","C1","D1","E1"})
        self.assertEqual(len(t["order"]), 5)
        for c in ("A1","B1","C1","D1"):
            x = b.explain(c)
            self.assertEqual(x["value"], "#CYCLE!")
            self.assertEqual(set(x["members"]), {"A1","B1","C1","D1"})
            cycle = x["cycle"]
            self.assertEqual(cycle[0], cycle[-1])
            self.assertIn(x["path"][-1], cycle)
            for path in (cycle, x["path"]):
                for a, p in zip(path,path[1:]):
                    self.assertIn(p, b.explain(a)["precedents"])
        self.assertEqual(b.explain("E1")["value"], "#BLOCKED!")
        self.assertEqual(b.explain("E1")["path"][:2], ["E1","D1"])
        b.edit({"A1": 2})
        self.assertEqual(b.explain("E1")["value"], 14)
        self.assertEqual(b.explain("Z1")["value"], 9)

    def test_replace_ranges_and_blanks(self):
        b = self.book({"B1":"=SUM(A1:A3,A1)*2", "C1":"=(B1+3)/2", "A1":2})
        self.assertEqual(b.explain("C1")["value"], 5.5)
        b.edit({"A2":3})
        self.assertEqual(b.explain("B1")["value"], 14)
        b.edit({"A2":None})
        self.assertEqual(b.explain("B1")["value"], 8)
        t = b.edit({"B1":"=A4-1"})
        self.assertEqual(t["edges"]["B1"], {"added":["A4"], "removed":["A1","A2","A3"]})
        self.assertEqual(b.edit({"A1":7})["order"], ["A1"])
        self.assertEqual(b.edit({"A1":7})["order"], [])

    def test_parser_diagnostics_and_recovery(self):
        b = self.book({"A1":"=1/0", "B1":"=A1+1","C1":"=B1", "D1":"=1+)"})
        self.assertEqual(b.explain("C1")["path"], ["C1","B1","A1"])
        self.assertEqual(b.explain("C1")["root_error"], "#DIV/0!")
        self.assertEqual(b.explain("D1")["value"], "#PARSE!")
        b.edit({"A1":"= -2 * (3+4) + 5", "D1":"=SUM(A1:C1)"})
        self.assertEqual(b.explain("D1")["value"], -25)
        with self.assertRaises(ValueError):
            b.edit({"A1":222, "bad!":7})
        self.assertEqual(b.explain("A1")["value"], -9)

    def test_mean_of_extreme_finite_inputs(self):
        tiny = float.fromhex("0x0.0000000000001p-1022")
        book = self.book({"A1": 1e308, "A2": 1e308, "B1": "=AVERAGE(A1:A2)",
                          "C1": "=SUM(A1:A2)", "D1": "=B1-A1"})
        self.assertEqual(book.explain("B1")["value"], 1e308)
        self.assertEqual(book.explain("C1")["value"], "#NUM!")
        self.assertEqual(book.explain("D1")["value"], 0)
        book.edit({"A3": -1e308, "A4": -1e308, "A5": 5, "B1": "=AVERAGE(A1:A5)"})
        self.assertEqual(book.explain("B1")["value"], 1)
        book.edit({"B1": "=AVERAGE(A1:A2)", "A1": tiny, "A2": tiny})
        self.assertEqual(book.explain("B1")["value"], tiny)

    def test_cause_paths_deduplicate_shared_cycle_and_keep_distinct_equal_errors(self):
        b = self.book({"A1": "=B1+C1", "B1": "=A1", "C1": "=A1", "D1": "=A1",
                       "E1": "=C1+D1+F1+G1", "F1": "=1/0", "G1": "=1/0"})
        causes = {record["origin"]:record for record in b.causes("E1")}
        self.assertEqual(set(causes), {"C1", "F1", "G1"})
        self.assertEqual(causes["C1"]["path"], ["E1", "C1"])
        self.assertEqual(causes["C1"]["entry_to_cycle"], ["C1", "A1"])
        self.assertEqual(causes["C1"]["cycle"], ["A1", "B1", "A1"])
        for origin in ("F1", "G1"):
            self.assertEqual(causes[origin]["path"], ["E1", origin])
            self.assertEqual(causes[origin]["code"], "#DIV/0!")

    def test_random_edits_match_cold_rebuild(self):
        rng = random.Random(487)
        cells = {f"A{i}":i for i in range(1,24)}
        b = self.book(cells)
        for _ in range(125):
            a, p, q = (f"A{rng.randrange(1,24)}" for _ in range(3))
            source = rng.choice([None, rng.randrange(-10,10), f"={p}+{q}", f"=SUM({p}:{q})", "=1/0", "=)"])
            b.edit({a:source})
            if source is None:
                cells.pop(a, None)
            else:
                cells[a] = source
            cold = Workbook(cells)
            for i in range(1,24):
                self.assertEqual(b.explain(f"A{i}"), cold.explain(f"A{i}"))


if __name__ == "__main__":
    unittest.main()
