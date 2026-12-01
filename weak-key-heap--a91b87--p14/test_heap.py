import unittest

from heap import collect


class CoreProbe(unittest.TestCase):
    def test_chain_and_self_reference(self):
        result = collect(set("TABCDXY"), set("TA"), {("Y", "X")},
                         {("A", "Y")}, {("T", "A"): "B", ("T", "B"): "C",
                                        ("T", "C"): "D", ("T", "X"): "Y"})
        self.assertEqual(result["live"], list("ABCDT"))
        self.assertEqual(result["rounds"], [["A", "T"], ["B"], ["C"], ["D"]])
        self.assertEqual(result["witness"]["D"], {"kind": "entry", "table": "T", "key": "C", "round": 3})
        self.assertEqual(result["cleared_weak"], [["A", "Y"]])
        self.assertEqual(result["removed_entries"], [["T", "X", "Y"]])
        self.assertEqual(result["single_wave"]["missed"], ["C", "D"])
        self.assertEqual(result["strong_table"]["extra"], ["X", "Y"])


if __name__ == "__main__":
    unittest.main()
