from fractions import Fraction as F
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from audit import audit
from model import Cake, PEOPLE, read_json
from pairproof import comparison
from protocol import allocate

ROOT = Path(__file__).resolve().parent


class PairProofTests(unittest.TestCase):
    def test_case_with_local_envy(self):
        c = Cake.parse(read_json(ROOT/"examples/cutter-advantage.json"))
        cert = allocate(c)
        audit(c,cert)
        p = comparison(c,cert,"A","C")
        self.assertEqual(p["parts"]["tail"]["margin"],"-1/18")
        self.assertEqual(p["parts"]["main"]["margin"],"1/6")
        self.assertEqual(p["margin"],"1/9")
        self.assertEqual(p["reconstruction"],{"holder":"C","trimmings_value":"1/6","restored_main_value":"1/3"})
        self.assertEqual(p["steps"],[1,2,3,5,6,7,8])

    def test_all_directions_and_roles(self):
        reasons = set()
        profiles = [read_json(ROOT/"examples"/name) for name in (
            "cutter-advantage.json","tied-main.json","zero-tail.json")]
        profiles.extend([{"bounds":[0,1],"density":{p:[0] for p in PEOPLE}},
                         {"bounds":[0,"1/3","2/3",1], "density":{"A":[1,1,1],"B":[3,0,0],"C":[1,1,1]}}])
        for data in profiles:
            c=Cake.parse(data)
            ledger=allocate(c)
            audit(c,ledger)
            for p,q in permutations(PEOPLE,2):
                proof=comparison(c,ledger,p,q)
                reasons.add(proof["reason"])
                for owner_key, who in (("own",p),("other",q)):
                    # Midpoint of each cell in the union of the original and allocated boundaries.
                    for phase,prefix in (("main","M"),("tail","T")):
                        spans=[part for part in ledger["allocation"][who] if part["id"].startswith(prefix)]
                        expected=F(0)
                        for span in spans:
                            l,r=map(F,span["span"])
                            knots=sorted(set(c.grid)|{l,r})
                            for a,b in zip(knots,knots[1:]):
                                m=(a+b)/2
                                if l<m<r:
                                    cell=next(i for i,k in enumerate(c.grid[1:]) if m<k)
                                    expected+=(b-a)*c.densities[p][cell]
                        self.assertEqual(F(proof["parts"][phase][owner_key]["value"]),expected)
                self.assertEqual(F(proof["margin"]),F(ledger["values"][p][p])-F(ledger["values"][p][q]))
        self.assertEqual(reasons,{"no_trimming","cutter_dominates_holder","holder_picked_first",
                                  "divider_cut_equal_trimmings","cutter_picked_before_divider"})

    def test_why_is_bound_to_audited_certificate(self):
        source=ROOT/"examples/cutter-advantage.json"
        cert=ROOT/"examples/cutter-advantage.cert.json"
        cmd=[sys.executable,"-B",str(ROOT/"cake.py"),"why",source]
        r=subprocess.run([*cmd,cert,"A","C","--json"],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(r.stdout),read_json(ROOT/"evidence/cutter-proof.json"))
        self.assertEqual(subprocess.run([*cmd,cert,"A","A"],capture_output=True).returncode,2)
        with TemporaryDirectory() as d:
            bad=read_json(cert)
            bad["events"][-1]["piece"]="T3"
            path=Path(d)/"bad.json"
            path.write_text(json.dumps(bad))
            result=subprocess.run([*cmd,path,"A","C"],capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
            self.assertEqual(result.stdout,"")
