import unittest
from core import InputError, analyze

HEADER = "step,logH,density\n"


class InverseTests(unittest.TestCase):
    def run_strip(self, rows, targets, limits=("0.1", "0.4")):
        return analyze(HEADER + rows, "0.2", targets, limits)

    def test_affine_known_answer_and_order(self):
        r = self.run_strip("b,1,.8\na,-1,.2\n", [".15"])
        self.assertEqual(r["targets"][0]["logH_ranges"], [["-0.5", "-0.5"]])
        self.assertEqual(r["gradient"]["value"], "0.3")
        self.assertEqual([p["step"] for p in r["curve"]], ["a", "b"])

    def test_plateau_joins_vertices_and_preserves_disconnected_roots(self):
        r = self.run_strip("a,0,.1\nb,1,.3\nc,2,.3\nd,3,.5\ne,4,.2\n",
                           [".1", ".3", "1"])
        self.assertEqual(r["targets"][0]["status"], "multiple")
        self.assertEqual(r["targets"][0]["logH_ranges"],
                         [["1", "2"], ["3.666666666667", "3.666666666667"]])
        self.assertEqual(r["targets"][1]["logH_ranges"], [["3", "3"]])
        self.assertEqual(r["targets"][2]["status"], "out_of_range")
        self.assertEqual(r["gradient"]["status"], "unresolved_endpoints")
        self.assertEqual([d["code"] for d in r["diagnostics"]],
                         ["below_base", "plateau", "reversal"])

    def test_reversal_inside_gradient_span(self):
        r = self.run_strip("a,0,.2\nb,1,.5\nc,2,.4\nd,3,.7\n", [])
        self.assertEqual(r["gradient"]["status"], "reversing_interval")

    def test_plateau_ambiguous_single_component(self):
        r = self.run_strip("a,0,.2\nb,1,.2\nc,2,.3\n", ["0"])
        self.assertEqual(r["targets"][0]["status"], "plateau")
        self.assertEqual(r["targets"][0]["logH_ranges"], [["0", "1"]])

    def test_reject_duplicate_or_nonfinite_and_reversed_bounds(self):
        for rows in ["a,0,.2\nb,0,.4", "a,0,NaN\nb,1,.5", "a,0,.2\na,1,.5"]:
            with self.subTest(rows=rows), self.assertRaises(InputError):
                self.run_strip(rows, [])
        with self.assertRaises(InputError):
            self.run_strip("a,0,.2\nb,1,.4", [], (".4", ".1"))
