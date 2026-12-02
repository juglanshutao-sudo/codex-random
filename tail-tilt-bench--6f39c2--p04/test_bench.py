import gzip
import itertools
import json
import math
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from pathlib import Path

from bench import evaluate
from model import ARMS, coins, factors, mass_function, proposal, simulate, tilt_factor

ROOT = Path(__file__).parent


def condition(p,k):
    return evaluate(dict(cases=[dict(name="test",probabilities=p,thresholds=[k])],
                         budget=32,repeats=4,seed=1))["conditions"][0]


def cli(*args):
    return subprocess.run([sys.executable,"-B",str(ROOT/"bench.py"),*args],
                          capture_output=True,text=True)


class ModelTests(unittest.TestCase):
    def test_independent_enumerated_moments(self):
        p=[D(".02"),D(".12"),D(".5"),D(".75"),D(".001")]
        mass=mass_function(p)
        for k in (1,2,3,4,5):
            tail=sum(mass[k:])
            for scale in factors(tilt_factor(p,k)).values():
                q,_,details=proposal(p,k,mass,tail,scale)
                a,b,m2=F(0),F(0),F(0)
                for bits in itertools.product((0,1),repeat=len(p)):
                    if sum(bits)<k:
                        continue
                    target=math.prod(F(x) if y else 1-F(x) for x,y in zip(p,bits))
                    prop=math.prod(F(x) if y else 1-F(x) for x,y in zip(q,bits))
                    a+=target
                    b+=prop
                    if prop:
                        m2+=target**2/prop
                self.assertAlmostEqual(float(tail/a.numerator*a.denominator),1)
                self.assertTrue(math.isclose(float(details["proposal_hit"]),float(b),rel_tol=1e-12))
                self.assertTrue(math.isclose(float(details["second_moment"]),float(m2),rel_tol=1e-12))
                self.assertTrue(math.isclose(float(details["variance_single"]),float(m2-a*a),rel_tol=1e-12,abs_tol=1e-25))

    def test_deterministic_support(self):
        for p,k,t in [([],0,1),([],2,0),([1,0,1],2,1),([1,0,1],3,0),([1,D(".5")],-4,1)]:
            c=condition(p,k)
            self.assertEqual(c["exact_tail"],t)
            for m in c["methods"].values():
                self.assertEqual(m["observed_mean"],t)
                self.assertEqual(m["variance_single"],0)

    def test_limiting_tilt_and_fixed_offsets(self):
        c=condition([1,0,D(".2"),D(".3")],3)
        self.assertEqual(c["exact_tail"],D(".06"))
        m=c["methods"]["matched"]
        self.assertEqual(m["theta"],"limit")
        self.assertEqual(m["observed_mean"],c["exact_tail"])
        self.assertEqual(m["trials"][0]["counts"],{"3":32})

    def test_central_negative_control(self):
        c=condition([D(".25")]*8,2)
        for a in ARMS:
            self.assertEqual(c["methods"][a],c["methods"]["plain"])

    def test_rare_tail_survives(self):
        c=condition([D("1e-100")]*4,4)
        self.assertEqual(c["exact_tail"],D("1e-400"))
        self.assertEqual(c["methods"]["matched"]["observed_mean"],D("1e-400"))

    def test_tilt_solves_mean_and_replay(self):
        p=[D(".01"),D(".2"),D(".4"),D(".9")]
        c=condition(p,3)
        self.assertEqual(c,condition(p,3))
        with localcontext() as ctx:
            ctx.prec=64
            mass=mass_function(p)
            q,w,_=proposal(p,3,mass,sum(mass[3:]),tilt_factor(p,3))
            self.assertLess(abs(sum(q)-3),D("1e-24"))
            trial=c["methods"]["matched"]["trials"][0]
            hist=simulate(coins(q),int(trial["seed"]),32,len(p))
            self.assertEqual(sum(hist),32)
            self.assertEqual(sum(hist[3:]),trial["hits"])
            self.assertEqual(sum(v*w[i] for i,v in enumerate(hist) if i>=3)/32,trial["estimate"])

    def test_near_certain_binomial_edges(self):
        spec=json.loads((ROOT/"fixtures/boundary.json").read_text(),parse_float=D)
        result=evaluate(spec)
        with localcontext() as ctx:
            ctx.prec=800
            for case,c in zip(spec["cases"],result["conditions"]):
                p=case["probabilities"]
                miss=(1-p[0])**len(p)
                hit=1-miss
                self.assertLess(c["exact_tail"],1)
                self.assertLess(abs((1-c["exact_tail"])/miss-1),D("1e-60"))
                for m in c["methods"].values():
                    for measured, expected in (
                        (m["variance_single"],miss*hit), (m["theory_se"],(miss*hit/2).sqrt()),
                        (m["theory_zero"],miss**2), (m["observed_bias"],miss)):
                        self.assertLess(abs(measured/expected-1),D("1e-60"))

    def test_optimal_limits_and_tiny_complement(self):
        p=[D("1e-100")]*4
        spec=dict(budget=2,repeats=2,seed=1,cases=[dict(name="edge",probabilities=p,thresholds=[0,4,5])])
        c0,cm,ci=evaluate(spec,optimal=True)["conditions"]
        self.assertEqual(c0["methods"]["optimal"]["variance_single"],0)
        self.assertEqual(ci["methods"]["optimal"]["variance_single"],0)
        self.assertEqual(cm["methods"]["optimal"]["theta"],"limit")
        with localcontext() as ctx:
            ctx.prec=900
            self.assertEqual(cm["exact_miss"],1-D("1e-400"))
            z=cm["methods"]["plain"]["theory_zero"]
            self.assertLess(abs((1-z)/D("2e-400")-1),D("1e-60"))

    def test_v3_objective_oracle(self):
        from audit import run
        audit=run()
        self.assertEqual(audit["studies"]["optimal"]["checked_second_moments"],75)
        self.assertEqual(audit["criteria"],dict(central_passes=3,central_count=3,rare_passes=3,rare_count=3))

    def test_cli_round_trip_and_invalid(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)
            output=folder/"report.json.gz"
            self.assertEqual(cli(ROOT/"fixtures/demo.json","--report",output).returncode,0)
            first=output.read_bytes()
            payload=json.loads(gzip.decompress(first))
            inp=folder/"input.json"
            inp.write_text(payload["input_json"])
            self.assertEqual(cli(inp,"--report",output).returncode,0)
            self.assertEqual(output.read_bytes(),first)
            for bad in ("{", "null", "[]", '{"budget": 3}',
                        payload["input_json"].replace("0.03","NaN"),
                        payload["input_json"].replace("0.03","true"),
                        payload["input_json"].replace("256","-1")):
                inp.write_text(bad)
                out=cli(inp,"--report",output)
                self.assertEqual(out.returncode,2)
                self.assertIn("error:",out.stderr)
                self.assertNotIn("Traceback",out.stderr)
                self.assertEqual(output.read_bytes(),first)
            original=inp.read_text()
            self.assertEqual(cli(inp,"--report",inp).returncode,2)
            self.assertEqual(inp.read_text(),original)
            self.assertEqual(cli(folder/"missing").returncode,2)


if __name__=="__main__":
    unittest.main()
