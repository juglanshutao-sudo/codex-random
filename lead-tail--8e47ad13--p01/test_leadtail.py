import contextlib
import io
import json
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

from leadtail import compound, moments, normal_stock, paired_histograms, parse, quantile, read_law, run, service
from spike import service as binomial_service


class ExperimentTests(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(Path(__file__).with_name("example.json").read_text())
        self.d, self.laws, *_ = parse(self.doc)

    def test_exact_against_closed_form_at_all_stocks(self):
        for lead in self.laws.values():
            p = compound(self.d, lead)
            self.assertEqual(sum(p.values()), 1)
            for r in range(-1, max(p) + 2):
                self.assertEqual(service(p, r), binomial_service(lead.items(), r))

    def test_all_moments_and_primary_effect(self):
        for law in self.laws.values():
            self.assertEqual(moments(law), (4, 4))
            self.assertEqual(moments(compound(self.d, law)), (10, 26))
            self.assertEqual(normal_stock(self.d, law, F(95, 100)), 19)
        a, b = [compound(self.d, v) for v in self.laws.values()]
        self.assertEqual(service(a, 19) - service(b, 19), F(163, 1280))
        self.assertEqual([quantile(v, F(95,100)) for v in (a,b)], [17,21])
        self.assertEqual([quantile(v, F(3,4)) for v in (a,b)], [15,9])

    def test_sparse_zero_and_boundary_quantile(self):
        half = {0:F(1,2),5:F(1,2)}
        self.assertEqual(compound(half,{0:F(1)}), {0:1})
        self.assertEqual(compound({0:F(1)},self.laws["B"]), {0:1})
        pmf = compound({2:F(1)}, half)
        self.assertEqual(quantile(pmf,F(1,2)), 0)
        self.assertEqual(quantile(pmf,F(50001,100000)), 10)
        self.assertEqual(service(pmf,9), F(1,2))

    def test_paired_streams_and_replay(self):
        identical = {name:self.laws["A"] for name in ("one","two")}
        h = paired_histograms(self.d, identical, 123, 927)
        self.assertEqual(h["one"],h["two"])
        self.assertEqual(sum(h["one"].values()),123)
        self.assertEqual(h,paired_histograms(self.d, identical, 123, 927))

    def test_invalid_input(self):
        for rows in ([],[[1,0]],[[1,-1]],[[1,1],[1,1]],[[True,1]],[[1,1.5]]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                read_law(rows)
        for field,value in (("targets",["1"]),("targets",["1/2","0.5"]),("cycles",0),("seeds",[1,1])):
            with self.subTest(field=field), self.assertRaises(ValueError):
                parse({**self.doc,field:value})

    def test_repeat_run_preserves_output(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            out = Path(td) / "experiment"
            run({**self.doc,"cycles":10,"seeds":[1,2]}, out)
            original = {p.name:p.read_bytes() for p in out.iterdir()}
            with self.assertRaises(ValueError):
                run(self.doc, out)
            self.assertEqual(original, {p.name:p.read_bytes() for p in out.iterdir()})


if __name__ == "__main__":
    unittest.main()
