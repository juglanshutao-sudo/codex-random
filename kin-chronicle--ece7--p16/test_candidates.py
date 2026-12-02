from itertools import product
from pathlib import Path
import random
import unittest

from bounds import Edge
from candidates import model_domains
from chronicle import audit, report_text

FORK = (Path(__file__).parent/"examples"/"forked-birth.ged").read_text()


class CandidateChecks(unittest.TestCase):
    def test_forked_proof(self):
        r = audit(FORK)
        self.assertEqual(len(r["conflicts"]), 1)
        c = r["conflicts"][0]
        self.assertEqual((c["kind"], c["scope"]), ("candidate-exhaustion", "family-model"))
        self.assertEqual([step["date_lines"] for step in c["steps"]], [[7], [12,14], [16]])
        self.assertEqual([step["excluded"] for step in c["steps"]], [[], [0], [0]])
        self.assertEqual([r["edges"][i]["rule"] for i in c["path"]], ["birth-family","life-order"])
        self.assertEqual([w["fits"] for w in r["events"]["@C@.BIRT"]["candidate_windows"]], [False, False])
        self.assertIn("1950", report_text(r))

    def test_one_supported_is_enough(self):
        for value in ["1900", "1950", "1850", "BET 1790 AND 1950", "AFT 1900",
                      "ABT 1900", "EST 1780", "CAL 1720", "JULIAN 3 MAR 1900"]:
            with self.subTest(value=value):
                r = audit(FORK.replace("DATE 1800", "DATE "+value))
                self.assertEqual(r["conflicts"], [])
                self.assertTrue(r["events"]["@C@.BIRT"]["candidate_windows"][0]["fits"])

    def test_uncertain_relation(self):
        r = audit(FORK.replace("PEDI BIRTH", "PEDI ADOPTED"))
        self.assertFalse(r["conflicts"])
        self.assertEqual([w["fits"] for w in r["events"]["@C@.BIRT"]["candidate_windows"]], [True,False])

    def test_equality_and_duplicate_claims(self):
        r = audit(FORK.replace("DATE 1800", "DATE 1 JAN 1850").replace("DATE 2000", "DATE 1 JAN 1850"))
        self.assertFalse(r["conflicts"])
        self.assertTrue(all(w["fits"] for w in r["events"]["@C@.BIRT"]["candidate_windows"]))

    def test_chain_of_disjoint_domains(self):
        # The first hole raises B to 4, the next raises C to 5, overrunning D.
        nodes = "ABCD"
        domains = {k: [(x,x) for x in xs] for k,xs in zip(nodes, [[2],[1,4],[3,5],[4]])}
        edges = [Edge(a,b,"test",()) for a,b in zip(nodes,nodes[1:])]
        lo, hi = model_domains(nodes, domains, edges)
        self.assertEqual([lo[n]["bound"] for n in nodes], [2,4,5,None])
        self.assertTrue(lo["D"]["failed"])
        self.assertTrue(hi["A"]["failed"])

    def test_enumerated_union_domains(self):
        rng = random.Random(1603)
        nodes = "ABCD"
        for i in range(400):
            domains = {n: [rng.choice([(1,1),(2,2),(3,3),(1,2),(2,3),(1,3)])
                           for _ in range(rng.randint(1,3))] for n in nodes}
            edges = [Edge(a,b,"test",()) for a in nodes for b in nodes if a < b and rng.random()<.55]
            forward, reverse = model_domains(nodes, domains, edges)
            valid = []
            for assignment in product(range(1,4), repeat=4):
                v = dict(zip(nodes, assignment))
                if (all(any(a <= v[n] <= b for a,b in domains[n]) for n in nodes)
                        and all(v[e.left] <= v[e.right] for e in edges)):
                    valid.append(v)
            self.assertEqual(not any(s["failed"] for s in forward.values()), bool(valid), i)
            self.assertEqual(not any(s["failed"] for s in reverse.values()), bool(valid), i)
            if valid:
                for n in nodes:
                    self.assertEqual(forward[n]["bound"], min(v[n] for v in valid))
                    self.assertEqual(reverse[n]["bound"], max(v[n] for v in valid))
                    for lo, hi in domains[n]:
                        minimum = max(lo, forward[n]["threshold"] or 1)
                        maximum = min(hi, reverse[n]["threshold"] or 3)
                        supported = {v[n] for v in valid if lo <= v[n] <= hi}
                        self.assertEqual(set(range(minimum, maximum+1)), supported, (i,n))
