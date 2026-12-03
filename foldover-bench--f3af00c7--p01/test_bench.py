import itertools
import json
import unittest
from pathlib import Path
from bench import design, augment, experiment, matrix, geometry
from oracle import verify

EXAMPLES = Path(__file__).parent/"examples"


class BenchTest(unittest.TestCase):
    def case(self,name):
        return json.loads((EXAMPLES/(name+".json")).read_text())

    def test_regular_half_and_complement(self):
        names,rows,terms = design(self.case("mirror"))
        self.assertTrue(all(r["A"]*r["B"]==r["C"]*r["D"] for r in rows))
        all_rows = augment(rows,"D")
        self.assertEqual({tuple(r[n] for n in names) for r in all_rows},
                         set(itertools.product((-1,1),repeat=4)))
        x = matrix(all_rows,terms)
        for i,j in itertools.combinations(range(len(terms)),2):
            self.assertEqual(sum(r[i]*r[j] for r in x),0)
        self.assertEqual(geometry(x,terms)[0]["rank"],11)

    def test_partial_negative_and_ols(self):
        result = experiment(self.case("partial"))
        self.assertIn(["+AB","-CD"],result["before"]["signed_aliases"])
        self.assertIn(["AB","CD","-3/5"],result["after"]["partial_inner_products"])
        self.assertNotIn(["+AB","-CD"],result["after"]["signed_aliases"])
        self.assertEqual(result["after"]["rank"],10)
        for term, estimate in result["after"]["estimable_ols"].items():
            self.assertAlmostEqual(estimate, result["spec"]["effects"].get(term,0))

    def test_targeted_and_counterexamples(self):
        spec = self.case("screen")
        result = experiment(spec)
        self.assertEqual(result["chosen_flip"],"A")
        self.assertEqual(result["before"]["marginal_contrast"]["A"],1.5)
        self.assertNotIn("A", result["before"]["estimable_ols"])
        self.assertEqual(result["after"]["estimable_ols"]["A"],0.0)
        self.assertNotIn("BD",result["after"]["estimable"])
        mirror = experiment(self.case("mirror"))
        self.assertNotIn("AB",mirror["after"]["estimable"])
        self.assertEqual(mirror["before"]["rank"],mirror["after"]["rank"])

    def test_all_terms_with_integer_oracle(self):
        for example in ("screen","partial","mirror"):
            names,rows,terms = design(self.case(example))
            for flip in ("",*names,"".join(names)):
                for n in (0,1,3,len(rows)):
                    x = matrix(augment(rows,flip,n),terms)
                    info, _ = geometry(x,terms)
                    for t in terms:
                        verify(x,terms,t,info)

    def test_errors(self):
        spec = self.case("screen")
        for changes in ({"sigma":-1}, {"flip":"ZZ"}, {"append":9}, {"generators":{"D":"Z"}},
                        {"effects":{"ABC":2}}, {"target":"Z"}, {"effects":{"A":float("nan")}}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                experiment({**spec,**changes})

    def test_reproducibility(self):
        spec = {**self.case("screen"),"sigma":2.5}
        self.assertEqual(experiment(spec),experiment(spec))
        self.assertNotEqual(experiment(spec)["run_sheet"],experiment({**spec,"seed":18})["run_sheet"])


if __name__ == "__main__":
    unittest.main()
