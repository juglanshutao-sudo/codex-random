from copy import deepcopy
import json
from itertools import combinations
from pathlib import Path
import random
import unittest

import allen
import proofcheck
import proofs
from test_court import fixture, network, run, HERE


class CertificateTests(unittest.TestCase):
    def test_trap_and_budget(self):
        doc = fixture("closed-trap.json")
        result = proofs.prove(doc,1000)
        self.assertEqual(result["status"],"unsat")
        cert = result["certificate"]
        self.assertEqual(proofcheck.check(doc,cert)["contradictions"],8)
        nodes = len(cert["nodes"])
        for b in (0,1,nodes-1):
            capped = proofs.prove(doc,b)
            self.assertEqual((capped["status"],capped["search"]["nodes"]),("unknown",b))
            self.assertNotIn("certificate",capped)
        self.assertEqual(proofs.prove(doc,nodes)["certificate"],cert)
        self.assertEqual(run("check-proof",HERE/"examples/closed-trap.json",
                             HERE/"evidence/v2-certificate.json").returncode,0)

    def test_tampering(self):
        doc=fixture("closed-trap.json")
        cert=proofs.prove(doc,50)["certificate"]
        for action in ("missing","extra","source","branch","endpoint","digest"):
            bad=deepcopy(cert)
            if action=="missing":
                bad["nodes"].pop()
            elif action=="extra":
                bad["nodes"].append(bad["nodes"][-1])
            elif action=="branch":
                bad["nodes"][1]={"split":bad["nodes"][0]["split"]}
            elif action=="digest":
                bad["network_sha256"]="0"*64
            else:
                edge=next(n["cycle"][0] for n in bad["nodes"] if "cycle" in n)
                edge[2 if action=="source" else 0] = "missing" if action=="source" else True
            with self.subTest(action=action), self.assertRaises(ValueError):
                proofcheck.check(doc,bad)
        eq=network(["a","b"],[("a","b",["eq"])])
        fake={"format":"interval-court/cases-1","network_sha256":proofs.fingerprint(eq),
              "nodes":[{"cycle":[[0,2,"row-0"],[2,0,"row-0"]]}]}
        with self.assertRaisesRegex(ValueError,"strict"):
            proofcheck.check(eq,fake)

    def test_self_empty_reversed_and_seeded(self):
        for choices in ([],["p"],["p","pi"],["o","m","s"]):
            doc=network(["x"],[("x","x",choices)])
            self.assertTrue(proofcheck.check(doc,proofs.prove(doc,500)["certificate"])["valid"])
        rng=random.Random(51901)
        for _ in range(200):
            claims=[]
            for a,b in combinations("ABCD",2):
                if rng.random()<0.5:
                    a,b=b,a
                claims.append((a,b,rng.sample(allen.LABELS,rng.randint(1,5))))
            doc=network(list("ABCD"),claims)
            expected=allen.evaluate(doc)["status"]
            result=proofs.prove(doc,5000)
            self.assertEqual(expected,result["status"])
            if expected=="sat":
                self.assertTrue(allen.replay(doc,result["model"])["valid"])
            else:
                self.assertTrue(proofcheck.check(doc,result["certificate"])["valid"])


if __name__=="__main__":
    unittest.main()
