import copy
import random
from sympy import groebner, sympify, symbols
from pathlib import Path
import tempfile
import unittest
from witness import prove, check, load, Invalid

PAIR = {"generators": ["2*x*y-2", "3*x-3*y^2"], "query": "y^3-1"}

class WitnessTests(unittest.TestCase):
    def test_hidden_member(self):
        proof = prove(PAIR)
        self.assertTrue(proof["member"])
        self.assertEqual(proof["multipliers"], ["1/2", "-1/3*y"])
        check(PAIR, proof)

    def test_nonmember(self):
        p = dict(PAIR, query="y^3+1")
        proof = prove(p)
        self.assertFalse(proof["member"])
        self.assertEqual(proof["remainder"], "2")
        check(p, proof)

    def test_arbitrary_claim(self):
        proof = prove(PAIR)
        for key, value in [("member",False), ("multipliers",["0","0"]), ("basis",[])]:
            with self.subTest(key=key), self.assertRaises(Invalid):
                check(PAIR, dict(proof, **{key:value}))

    def test_incomplete_basis(self):
        p = {"generators":["x*y-1","x-y^2"],"query":"y^3-1"}
        fake = {"format":"ideal-witness/1", "order":"lex:x>y","basis":[
            {"polynomial":"x*y - 1","multipliers":["1","0"]},
            {"polynomial":"x - y**2","multipliers":["0","1"]}],
            "remainder":"y**3 - 1","member":False,"multipliers":["0","0"]}
        with self.assertRaisesRegex(Invalid, "critical pair"):
            check(p, fake)

    def test_zero_and_unit_ideals(self):
        for generators, query, expected in [([],"0",True),([],"x",False),
                (["0","0"],"2/3",False),(["0","3/5","0"],"x^2+y^2",True)]:
            p = dict(generators=generators,query=query)
            proof = prove(p)
            self.assertEqual(proof["member"],expected)
            check(p,proof)

    def test_wrong_query_and_forged_basis_rows(self):
        proof = prove(PAIR)
        with self.assertRaises(Invalid):
            check(dict(PAIR,query="y^3"),proof)
        damaged = copy.deepcopy(proof)
        damaged["basis"][0]["multipliers"][0] = "127"
        with self.assertRaises(Invalid):
            check(PAIR,damaged)

    def test_reduced_basis_independent_reference(self):
        x,y = symbols("x y")
        rng = random.Random(7901)
        pool = [1,x,y,x*y,x**2,y**2]
        for _ in range(40):
            inputs = [sum(rng.randrange(-2,3)*m for m in rng.sample(pool,3))
                      for _ in range(rng.randint(1,3))]
            query = sum(rng.randrange(-3,4)*m for m in rng.sample(pool,3))
            p = dict(generators=list(map(str,inputs)), query=str(query))
            proof = prove(p)
            check(p,proof)
            oracle = groebner(inputs,x,y,domain="QQ",order="lex")
            self.assertEqual([sympify(row["polynomial"]) for row in proof["basis"]], list(oracle))
            self.assertEqual(sympify(proof["remainder"]), oracle.reduce(sympify(query))[1])

    def test_duplicate_fields_fail_at_any_level(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "data.json"
            samples = [
                '{"generators":["x"],"query":"x","query":"1"}',
                '{"member":true,"member":false}',
                '{"basis":[{"polynomial":"1","polynomial":"x"}]}',
            ]
            for raw in samples:
                file.write_text(raw)
                with self.subTest(raw=raw), self.assertRaisesRegex(Invalid,"duplicate JSON key"):
                    load(file)

    def test_operand_errors(self):
        for bad in ["a","0.5*x","x/(x+y)","x^-1","y/0","open('x')","x @ y"]:
            with self.subTest(bad=bad), self.assertRaises(Invalid):
                prove(dict(PAIR,query=bad))

if __name__ == "__main__":
    unittest.main()
