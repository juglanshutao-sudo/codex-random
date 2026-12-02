import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

from tally import decode, ModelError


def machine(rows, finals=None, start="s"):
    return {"start": start, "final": finals if finals is not None else {"f": 0},
            "arcs": [dict(id=f"a{i}", src=s, dst=t, read=r, write=o, cost=c)
                     for i, (s, t, r, o, c) in enumerate(rows)]}


def check_trace(case, m, word, trace):
    from fractions import Fraction
    arcs = {a["id"]: a for a in m["arcs"]}
    state, offset, output, cost = m["start"], 0, "", Fraction(0)
    for step in trace["steps"]:
        arc = arcs[step["id"]]
        case.assertEqual((state, offset), (arc["src"], step["span"][0]))
        case.assertTrue(word.startswith(arc["read"], offset))
        offset += len(arc["read"])
        case.assertEqual(offset, step["span"][1])
        state = arc["dst"]
        output += arc["write"]
        cost += Fraction(arc["cost"])
    case.assertEqual(len(word), offset)
    case.assertEqual(state, trace["final_state"])
    case.assertEqual(output, trace["output"])
    cost += Fraction(m["final"][state])
    case.assertEqual(cost, Fraction(trace["cost"]))


class DecoderTests(unittest.TestCase):
    def assert_result(self, m, word, cost, paths, outputs):
        result = decode(m, word)
        self.assertEqual((result["cost"], result["paths"], result["outputs"]), (cost, paths, outputs))
        check_trace(self, m, word, result["best"])
        if paths != "one":
            alt = result["alternative"]
            check_trace(self, m, word, alt)
            self.assertEqual(alt["cost"], cost)
            self.assertNotEqual(result["best"]["steps"], alt["steps"])
            if outputs != "one":
                self.assertNotEqual(result["best"]["output"], alt["output"])
        return result

    def test_competing_decimal_paths_and_final_state_costs(self):
        m = machine([("s","q","a","A","0.1"),("q","f","b","B","0.2"),
                     ("s","g","ab","X","0.3"),("s","h","ab","Y","0.299999999")],
                    {"f":0,"g":"0.000000001","h":"0.000000001"})
        self.assert_result(m, "ab", "0.3", "multiple", "multiple")

    def test_output_segmentation_does_not_create_ambiguity(self):
        m = machine([("s","q","a","λ",1),("q","f","b","🙂",0),("s","f","ab","λ🙂",1)])
        self.assert_result(m, "ab", "1", "multiple", "one")

    def test_zero_cost_silent_and_productive_cycles(self):
        m = machine([("s","q","","",0),("q","s","","",0),("q","f","X","A",1)])
        self.assert_result(m, "X", "1", "infinite", "one")
        m["arcs"][0]["write"] = "!"
        result = self.assert_result(m, "X", "1", "infinite", "infinite")
        self.assertTrue(result["pump"]["cycle"])

    def test_silent_loop_and_distinct_finite_outputs(self):
        m = machine([("s","s","","",0),("s","f","z","",0),("s","f","z","Z",0)])
        result=self.assert_result(m,"z","0","infinite","multiple")
        self.assertEqual(result["pump"]["cycle"],["a0"])
        self.assertEqual(result["pump"]["cycle_output"],"")

    def test_dead_and_positive_cycles_do_not_affect_optima(self):
        m = machine([("s","s","","!",1),("s","d","","",0),("d","d","","?",0),
                     ("s","f","🙂","ok",0),("f","g","","",1),("g","g","","*",0)], {"f":0,"g":0})
        self.assert_result(m,"🙂","0","one","one")
        self.assertEqual(decode(m,"?")["status"],"no_match")

    def test_empty_final_acceptance_and_post_input_insertions(self):
        m = machine([("s","f","","!",0)], {"s":1,"f":1})
        self.assert_result(m,"","1","multiple","multiple")
        self.assert_result(machine([],{"s":"2.05"}),"","2.05","one","one")

    def test_invalid_model(self):
        for cost in (-1, True, "0.0000000001", "NaN", 0.1):
            with self.subTest(cost=cost), self.assertRaises(ModelError):
                decode(machine([("s","f","x","X",cost)]),"x")
        m = machine([("s","f","","",0)]*2)
        m["arcs"][1]["id"]="a0"
        with self.assertRaises(ModelError):
            decode(m,"")

    def test_random_acyclic_oracle(self):
        rng = random.Random(6684)
        for index in range(350):
            rows = []
            for i in range(4):
                for j in range(i+1,5):
                    for _ in range(rng.randrange(3)):
                        rows.append((str(i),str(j),rng.choice(["","a","aa","b"]),
                                     rng.choice(["","a","aa","b"]),rng.randrange(3)))
            finals = {str(j):rng.randrange(3) for j in range(5) if rng.random()<0.5}
            m = machine(rows,finals,start="0")
            word = rng.choice(["","a","aa","b","ab","aaa"])
            accepted = []
            def walk(state, pos, output, cost):
                if state in finals and pos==len(word):
                    accepted.append((cost+finals[state],output))
                for src,dst,read,write,weight in rows:
                    if state==src and word.startswith(read,pos):
                        walk(dst,pos+len(read),output+write,cost+weight)
            walk("0",0,"",0)
            with self.subTest(index=index):
                if not accepted:
                    self.assertEqual(decode(m,word)["status"],"no_match")
                    continue
                low=min(c for c,_ in accepted)
                outs=[s for c,s in accepted if c==low]
                self.assert_result(m,word,str(low),"one" if len(outs)==1 else "multiple",
                                   "one" if len(set(outs))==1 else "multiple")

if __name__=="__main__":
    unittest.main()
